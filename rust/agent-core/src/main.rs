use serde::Deserialize;
use serde_json::{json, Value};
use std::{env, path::PathBuf, process::Stdio};
use tokio::{io::{AsyncBufReadExt, AsyncReadExt, BufReader}, process::Command, time::{timeout, Duration}};

#[derive(Deserialize)]
struct Request {
    prompt: String,
    workspace: String,
    #[serde(default)] conversation_id: Option<String>,
    #[serde(default)] agy_path: Option<String>,
    #[serde(default = "default_timeout")] timeout_seconds: u64,
}
fn default_timeout() -> u64 { 900 }

fn emit(value: Value) {
    println!("{}", value);
}

#[tokio::main]
async fn main() {
    let mut input = String::new();
    if let Err(e) = tokio::io::stdin().read_to_string(&mut input).await {
        emit(json!({"event":"error","error":format!("stdin: {e}")}));
        std::process::exit(1);
    }
    let req: Request = match serde_json::from_str(&input) {
        Ok(v) => v,
        Err(e) => { emit(json!({"event":"error","error":format!("invalid request: {e}")})); std::process::exit(2); }
    };
    if req.prompt.trim().is_empty() {
        emit(json!({"event":"error","error":"prompt kosong"}));
        std::process::exit(2);
    }
    let workspace = match PathBuf::from(&req.workspace).canonicalize() {
        Ok(p) if p.is_dir() => p,
        _ => { emit(json!({"event":"error","error":"workspace tidak ditemukan atau bukan direktori"})); std::process::exit(2); }
    };
    let agy = req.agy_path.unwrap_or_else(|| "agy".to_string());
    let mut cmd = Command::new(agy);
    cmd.arg("-p").arg(&req.prompt)
        .arg("--output-format").arg("stream-json")
        .arg("--print-timeout").arg(format!("{}s", req.timeout_seconds))
        .current_dir(workspace)
        .stdout(Stdio::piped()).stderr(Stdio::piped());
    if let Some(id) = req.conversation_id.as_deref().filter(|s| !s.is_empty()) {
        cmd.arg("--conversation").arg(id);
    }
    let child = match cmd.spawn() {
        Ok(c) => c,
        Err(e) => { emit(json!({"event":"error","error":format!("gagal menjalankan Antigravity CLI: {e}")})); std::process::exit(3); }
    };
    let result = timeout(Duration::from_secs(req.timeout_seconds + 15), collect(child)).await;
    match result {
        Ok(Ok((code, final_result))) => {
            if let Some(r) = final_result { emit(json!({"event":"result","result":r})); }
            else { emit(json!({"event":"error","error":format!("CLI keluar tanpa result (exit {:?})", code)})); std::process::exit(4); }
        }
        Ok(Err(e)) => { emit(json!({"event":"error","error":e})); std::process::exit(4); }
        Err(_) => { emit(json!({"event":"error","error":"timeout menunggu Antigravity CLI"})); std::process::exit(5); }
    }
}

async fn collect(mut child: tokio::process::Child) -> Result<(Option<i32>, Option<Value>), String> {
    let stdout = child.stdout.take().ok_or("stdout tidak tersedia")?;
    let stderr = child.stderr.take().ok_or("stderr tidak tersedia")?;
    let mut lines = BufReader::new(stdout).lines();
    let stderr_task = tokio::spawn(async move {
        let mut r = BufReader::new(stderr);
        let mut line = String::new();
        let mut all = String::new();
        while r.read_line(&mut line).await.unwrap_or(0) > 0 {
            all.push_str(&line); line.clear();
            if all.len() > 16_384 { break; }
        }
        all
    });
    let mut final_result = None;
    while let Some(line) = lines.next_line().await.map_err(|e| e.to_string())? {
        let event: Value = match serde_json::from_str(&line) { Ok(v) => v, Err(_) => continue };
        match event.get("event").and_then(Value::as_str).unwrap_or("") {
            "init" => emit(json!({"event":"init","conversation_id":event.get("conversation_id")})),
            "step_update" => emit(json!({"event":"step_update","data":event.get("step_update")})),
            "result" => final_result = event.get("result").cloned(),
            _ => {}
        }
    }
    let status = child.wait().await.map_err(|e| e.to_string())?;
    let stderr_text = stderr_task.await.unwrap_or_default();
    if !status.success() && final_result.is_none() {
        return Err(if stderr_text.trim().is_empty() { format!("CLI exit code {:?}", status.code()) } else { stderr_text });
    }
    Ok((status.code(), final_result))
}
