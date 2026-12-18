//! The script runtime: V8 (decision 0006).

use crate::budget::Watchdog;
use kernel::Result;
use std::{
    cell::RefCell,
    rc::{Rc, Weak},
    sync::Once,
};

static INIT: Once = Once::new();

type Instance = RefCell<v8::OwnedIsolate>;

thread_local! {
    // All simultaneous contexts on a thread must use the same isolate.
    // V8 requires stacked isolates to be destroyed in reverse order, but
    // rule reloads can discard the older context first. Keep only a lookup
    // here. Windows may have stopped V8 workers by thread-local teardown.
    static CURRENT: RefCell<Weak<Instance>> = const { RefCell::new(Weak::new()) };
}

fn acquire() -> Rc<Instance> {
    CURRENT.with_borrow_mut(|current| {
        if let Some(isolate) = current.upgrade() {
            return isolate;
        }
        INIT.call_once(|| {
            let platform = v8::new_default_platform(0, false).make_shared();
            v8::V8::initialize_platform(platform);
            v8::V8::initialize();
        });
        let isolate = Rc::new(RefCell::new(v8::Isolate::new(v8::CreateParams::default())));
        *current = Rc::downgrade(&isolate);
        isolate
    })
}

pub struct V8 {
    // Field drop order matters. Release global handles, stop the worker,
    // then dispose the native isolate while the caller is still alive.
    context: v8::Global<v8::Context>,
    watchdog: Rc<Watchdog>,
    isolate: Rc<Instance>,
}

impl V8 {
    pub fn new() -> Self {
        let instance = acquire();
        let watchdog = Watchdog::acquire(instance.borrow().thread_safe_handle());
        let context = {
            let mut active = instance.borrow_mut();
            let isolate = &mut *active;
            v8::scope!(let scope, isolate);
            let context = v8::Context::new(scope, Default::default());
            {
                let scope = &mut v8::ContextScope::new(scope, context);
                install_math(scope, context);
                let name = v8::String::new(scope, "__enter").unwrap();
                let enter = v8::Function::new(scope, crate::budget::enter).unwrap();
                context.global(scope).set(scope, name.into(), enter.into());
                let name = v8::String::new(scope, "__raycast").unwrap();
                let cast = v8::Function::new(scope, raycast).unwrap();
                context.global(scope).set(scope, name.into(), cast.into());
            }
            v8::Global::new(scope, context)
        };
        Self {
            context,
            watchdog,
            isolate: instance,
        }
    }
}

/// The exception a try-catch scope caught, as `file:line: message`.
fn exception(tc: &mut v8::PinnedRef<'_, v8::TryCatch<v8::HandleScope>>) -> kernel::Error {
    if tc.has_terminated() {
        // The watchdog reports the interrupted rule after V8 has unwound.
        return "script terminated".into();
    }
    let Some(exception) = tc.exception() else {
        return "script failed without an exception".into();
    };
    let text = exception.to_rust_string_lossy(tc);
    let Some(message) = tc.message() else {
        return text.into();
    };
    let file = message
        .get_script_resource_name(tc)
        .map(|s| s.to_rust_string_lossy(tc))
        .unwrap_or_default();
    let line = message.get_line_number(tc).unwrap_or_default();
    format!("{file}:{line}: {text}").into()
}

impl V8 {
    /// Runs a script in the global scope and returns its value as a string.
    pub fn eval(&mut self, name: &str, js: &str) -> Result<String> {
        self.watchdog.run(name, || {
            self.eval_in(&mut self.isolate.borrow_mut(), name, js)
        })
    }

    /// Calls `__tick` of the prelude and returns the commands of the rules,
    /// one per line, with optional packed numerical fields.
    pub fn tick(
        &mut self,
        state: &[f64],
        tick: u64,
        input: [f64; 3],
        extras: &str,
        observe: bool,
        surfaces: Rc<kernel::Surfaces>,
    ) -> Result<(String, Vec<u8>)> {
        self.watchdog.run("script host", || {
            // Contexts on this thread share one isolate. Limit access to
            // this immutable collision frame to the active tick, including
            // the error path when a rule throws.
            let mut active = self.isolate.borrow_mut();
            active.set_slot(surfaces);
            let result = self.tick_in(&mut active, state, tick, input, extras, observe);
            active.remove_slot::<Rc<kernel::Surfaces>>();
            result
        })
    }

    fn eval_in(&self, isolate: &mut v8::OwnedIsolate, name: &str, js: &str) -> Result<String> {
        v8::scope_with_context!(let scope, isolate, &self.context);
        v8::tc_scope!(let tc, scope);
        let code = v8::String::new(tc, js).ok_or("script is too long")?;
        let file = v8::String::new(tc, name).ok_or("script name is too long")?;
        let origin = v8::ScriptOrigin::new(
            tc,
            file.into(),
            0,
            0,
            false,
            0,
            None,
            false,
            false,
            false,
            None,
        );
        match v8::Script::compile(tc, code, Some(&origin)).and_then(|s| s.run(tc)) {
            Some(value) => Ok(value.to_rust_string_lossy(tc)),
            None => Err(exception(tc)),
        }
    }

    fn tick_in(
        &self,
        isolate: &mut v8::OwnedIsolate,
        state: &[f64],
        tick: u64,
        input: [f64; 3],
        extras: &str,
        observe: bool,
    ) -> Result<(String, Vec<u8>)> {
        v8::scope_with_context!(let scope, isolate, &self.context);
        v8::tc_scope!(let tc, scope);
        let global = tc.get_current_context().global(tc);
        let name = v8::String::new(tc, "__tick").unwrap();
        let function = global
            .get(tc, name.into())
            .and_then(|f| v8::Local::<v8::Function>::try_from(f).ok())
            .ok_or("the script context has no __tick")?;

        let buffer = v8::ArrayBuffer::new(tc, size_of_val(state));
        if let Some(data) = buffer.data() {
            // SAFETY: the buffer was just made with room for `state`, and no
            // script runs while it is written.
            unsafe {
                std::ptr::copy_nonoverlapping(
                    state.as_ptr().cast::<u8>(),
                    data.as_ptr().cast::<u8>(),
                    size_of_val(state),
                );
            }
        }
        let array = v8::Float64Array::new(tc, buffer, 0, state.len()).ok_or("out of memory")?;
        let extras = v8::String::new(tc, extras).ok_or("the world is too large for the rules")?;
        let args: [v8::Local<v8::Value>; 7] = [
            array.into(),
            v8::Number::new(tc, tick as f64).into(),
            v8::Number::new(tc, input[0]).into(),
            v8::Number::new(tc, input[1]).into(),
            v8::Number::new(tc, input[2]).into(),
            extras.into(),
            v8::Boolean::new(tc, observe).into(),
        ];
        let Some(result) = function.call(tc, global.into(), &args) else {
            return Err(exception(tc));
        };
        if result.is_string() {
            return Ok((result.to_rust_string_lossy(tc), Vec::new()));
        }
        let pair =
            v8::Local::<v8::Array>::try_from(result).map_err(|_| "invalid command buffer")?;
        let text = pair
            .get_index(tc, 0)
            .filter(|v| v.is_string())
            .ok_or("missing commands")?;
        let fields = pair
            .get_index(tc, 1)
            .and_then(|v| v8::Local::<v8::Float64Array>::try_from(v).ok())
            .ok_or("missing command data")?;
        if observe || fields.byte_length() > 65536 * 8 {
            return Err("invalid command buffer".into());
        }
        let mut bytes = vec![0; fields.byte_length()];
        if fields.copy_contents(&mut bytes) != bytes.len() {
            return Err("incomplete command data".into());
        }
        Ok((text.to_rust_string_lossy(tc), bytes))
    }
}

/// The prelude validates the six coordinates and any excluded IDs.
/// A miss returns undefined. Null signals invalid physics coordinates.
fn raycast(
    scope: &mut v8::PinScope<'_, '_>,
    args: v8::FunctionCallbackArguments,
    mut rv: v8::ReturnValue,
) {
    let n = |i| args.get(i).number_value(scope).unwrap_or(f64::NAN);
    let from = [n(0) as f32, n(1) as f32, n(2) as f32];
    let to = [n(3) as f32, n(4) as f32, n(5) as f32];
    let ignore: Vec<_> = (6..args.length()).map(|i| n(i) as u64).collect();
    let Some(surfaces) = scope.get_slot::<Rc<kernel::Surfaces>>() else {
        return rv.set_null();
    };
    let hit = match surfaces.raycast(from, to, &ignore) {
        Ok(Some(hit)) => hit,
        Ok(None) => return rv.set_undefined(),
        Err(_) => return rv.set_null(),
    };
    let [x, y, z] = hit.point;
    let [nx, ny, nz] = hit.normal;
    let values = [
        hit.id as f64,
        hit.distance as f64,
        x as f64,
        y as f64,
        z as f64,
        nx as f64,
        ny as f64,
        nz as f64,
    ]
    .map(|v| v8::Number::new(scope, v).into());
    rv.set(v8::Array::new_with_elements(scope, &values).into());
}

/// One host function per math function, from the `libm` crate.
macro_rules! math_functions {
    (one: $($one:ident)*; two: $($two:ident)*) => {
        $(fn $one(
            scope: &mut v8::PinScope<'_, '_>,
            args: v8::FunctionCallbackArguments,
            mut rv: v8::ReturnValue,
        ) {
            let x = args.get(0).number_value(scope).unwrap_or(f64::NAN);
            rv.set_double(libm::$one(x));
        })*
        $(fn $two(
            scope: &mut v8::PinScope<'_, '_>,
            args: v8::FunctionCallbackArguments,
            mut rv: v8::ReturnValue,
        ) {
            let x = args.get(0).number_value(scope).unwrap_or(f64::NAN);
            let y = args.get(1).number_value(scope).unwrap_or(f64::NAN);
            rv.set_double(libm::$two(x, y));
        })*

        /// Puts the functions on a global object `__math`. The prelude moves
        /// them onto `Math` and removes the object.
        fn install_math(scope: &mut v8::PinScope<'_, '_>, context: v8::Local<v8::Context>) {
            let math = v8::Object::new(scope);
            $(
                let name = v8::String::new(scope, stringify!($one)).unwrap();
                let function = v8::Function::new(scope, $one).unwrap();
                math.set(scope, name.into(), function.into());
            )*
            $(
                let name = v8::String::new(scope, stringify!($two)).unwrap();
                let function = v8::Function::new(scope, $two).unwrap();
                math.set(scope, name.into(), function.into());
            )*
            let name = v8::String::new(scope, "__math").unwrap();
            context.global(scope).set(scope, name.into(), math.into());
        }
    };
}

// V8's own versions of these, and the C library's, do not give the same bits
// on every system (decision 0006). `sqrt` is exact everywhere and stays V8's.
math_functions! {
    one: sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh exp expm1 log log1p log2 log10 cbrt;
    two: atan2 pow hypot
}
