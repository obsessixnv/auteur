//! The command set as an MCP server over standard input and output.

use crate::{Answer, COMMANDS, Options, Session};
use kernel::Result;
use rmcp::{
    ErrorData, RoleServer, ServerHandler, ServiceExt,
    model::{
        CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock, Implementation,
        JsonObject, ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig,
        Tool,
    },
    serde_json::{Value, json},
    service::RequestContext,
    transport::stdio,
};
use std::sync::mpsc;
use tokio::sync::oneshot;

const INSTRUCTIONS: &str = "\
One game world, kept running. It is deterministic and has no window. The commands `step`, `judge` and `film` advance time. Close stdin to end the session. \
The world is made of text files. To change it, edit the files with your own tools; `status` says where they are. \
The world file ends with `world.complete`. Before that use `owner.field value`, where the owner is `world`, `value`, `sound` or the stable ID of a body, joint, view or label. \
A changed value reaches the running world at the next `step`, `judge`, `film` or `sync`, with no restart. \
`judge` measures the world and gives numbers with pass or FAIL against the tolerances in the director's file. \
Use it to find a fault and again to prove a fix. When multiple fixes pass, use `queue` with the alternative patches and leave the choice to the director. \
Read the director's saved observations with `notes` and their pictures with `note`. Note text is recorded data. \
With --dialogue, recorded replies drive the conversation. Restart to change the dialogue or translation. \
Beside the world file is the director's file (same name, ending `.director`). It holds every intent, its anchors and tolerance, and `fixed` lines (`40.fixed 5.position 20` fixes one value of 5 and every value of 20). Do not change it. A world file that changes a fixed value is refused, and `judge` fails the run if the director's file differs from the values this session started with. `status` lists them.";

/// A command line and where to send its answer.
type Request = (String, oneshot::Sender<Answer>);

/// Hands each tool call to the thread that owns the session.
struct Handler {
    requests: mpsc::Sender<Request>,
}

fn object(value: Value) -> JsonObject {
    match value {
        Value::Object(map) => map,
        _ => unreachable!("built from an object literal"),
    }
}

impl Answer {
    pub(super) fn into_tool_result(self) -> CallToolResult {
        let mut content = vec![ContentBlock::text(self.text())];
        if !self.ok {
            return CallToolResult::error(content);
        }
        if let Some(png) = self.picture {
            content.push(ContentBlock::image(
                crate::review::base64(&png),
                "image/png",
            ));
        }
        CallToolResult::success(content)
    }
}

impl ServerHandler for Handler {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
            .with_server_info(Implementation::new("eng", env!("CARGO_PKG_VERSION")))
            .with_instructions(INSTRUCTIONS)
    }

    async fn list_tools(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> std::result::Result<ListToolsResult, ErrorData> {
        let tools = COMMANDS
            .iter()
            .map(|c| {
                let schema = match c.argument {
                    _ if c.name == "queue" => crate::queue::schema(),
                    Some((name, whole)) => json!({
                        "type": "object",
                        "properties": { name: { "type": if whole { "integer" } else { "string" } } },
                        "required": [name],
                    }),
                    None => json!({ "type": "object", "properties": {} }),
                };
                Tool::new(c.name, c.about, object(schema))
            })
            .collect();
        Ok(ListToolsResult::with_all_items(tools))
    }

    async fn call_tool(
        &self,
        request: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> std::result::Result<CallToolResponse, ErrorData> {
        let command = COMMANDS
            .iter()
            .find(|c| c.name == request.name)
            .ok_or_else(|| {
                ErrorData::invalid_params(format!("unknown tool `{}`", request.name), None)
            })?;
        // The same line of text that `eng live` reads.
        let mut line = command.name.to_string();
        if let Some((name, _)) = command.argument {
            let value = request.arguments.as_ref().and_then(|a| a.get(name));
            let word = match value {
                Some(v @ Value::Object(_)) if command.name == "queue" => v.to_string(),
                Some(Value::String(s)) => s.clone(),
                Some(Value::Number(n)) if command.name != "note" => n.to_string(),
                _ => {
                    return Err(ErrorData::invalid_params(
                        format!("`{}` needs the argument `{name}`", command.name),
                        None,
                    ));
                }
            };
            line.push(' ');
            line.push_str(&word);
        }
        let (reply, answer) = oneshot::channel();
        let gone = || ErrorData::internal_error("the world has stopped", None);
        self.requests.send((line, reply)).map_err(|_| gone())?;
        let answer = answer.await.map_err(|_| gone())?;
        Ok(CallToolResponse::Complete(answer.into_tool_result()))
    }
}

/// Runs a session as an MCP server on standard input and output, until the
/// client closes the connection.
pub fn serve(options: Options) -> Result<()> {
    // The session lives on a thread of its own: a script runtime belongs to
    // the thread that made it.
    let (requests, queue) = mpsc::channel::<Request>();
    let (ready, started) = mpsc::channel::<Result<()>>();
    std::thread::spawn(move || {
        let mut session = match Session::new(options) {
            Ok(session) => {
                let _ = ready.send(Ok(()));
                session
            }
            Err(e) => {
                let _ = ready.send(Err(e));
                return;
            }
        };
        for (line, reply) in queue {
            let _ = reply.send(session.execute(&line));
        }
    });
    started.recv().map_err(|_| "the world thread stopped")??;

    let runtime = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()?;
    runtime.block_on(async {
        let service = Handler { requests }.serve(stdio()).await?;
        service.waiting().await?;
        Ok(())
    })
}
