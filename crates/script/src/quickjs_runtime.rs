//! QuickJS behind [`Runtime`].

use crate::Runtime;
use kernel::Result;
use rquickjs::{CatchResultExt, Coerced, Context, Function, TypedArray, context::EvalOptions};

pub struct QuickJs {
    context: Context,
}

impl QuickJs {
    pub fn new() -> Result<Self> {
        let runtime = rquickjs::Runtime::new().map_err(|e| e.to_string())?;
        let context = Context::full(&runtime).map_err(|e| e.to_string())?;
        Ok(Self { context })
    }
}

impl Runtime for QuickJs {
    fn eval(&mut self, name: &str, js: &str) -> Result<String> {
        self.context.with(|ctx| {
            let mut options = EvalOptions::default();
            options.filename = Some(name.to_string());
            let value: Coerced<String> = ctx
                .eval_with_options(js, options)
                .catch(&ctx)
                .map_err(|e| e.to_string())?;
            Ok(value.0)
        })
    }

    fn tick(&mut self, state: &[f64], tick: u64, input: [f64; 3]) -> Result<Vec<f64>> {
        self.context.with(|ctx| {
            let function: Function = ctx
                .globals()
                .get("__tick")
                .map_err(|_| "the script context has no __tick")?;
            let array =
                TypedArray::<f64>::new_copy(ctx.clone(), state).map_err(|e| e.to_string())?;
            let commands: TypedArray<f64> = function
                .call((array, tick as f64, input[0], input[1], input[2]))
                .catch(&ctx)
                .map_err(|e| e.to_string())?;
            let mut out = vec![0.0f64; commands.len()];
            if let Some(bytes) = commands.as_raw() {
                // SAFETY: the array holds `len` numbers, and no script runs
                // while they are read.
                unsafe {
                    std::ptr::copy_nonoverlapping(
                        bytes.as_ptr().cast::<u8>(),
                        out.as_mut_ptr().cast::<u8>(),
                        size_of_val(out.as_slice()),
                    );
                }
            }
            Ok(out)
        })
    }
}
