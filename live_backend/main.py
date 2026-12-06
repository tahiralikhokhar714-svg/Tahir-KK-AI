
import os
import asyncio
import base64
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from google import genai
from google.genai import types

app = FastAPI()

MODEL = os.getenv(
    "GEMINI_LIVE_MODEL",
    "gemini-3.1-flash-live-preview"
)

PAGE = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {font-family:Arial;background:#101827;color:white;padding:20px}
button {padding:14px;margin:5px;border:0;border-radius:10px;cursor:pointer}
#start {background:#2563eb;color:white}
#stop {background:#555;color:white}
#status {padding:12px;background:#263449;border-radius:10px}
</style>
</head>
<body>
<h2>🎙️ Tahir AI Live Voice</h2>
<p id="status">Disconnected</p>
<button id="start">Connect & Talk</button>
<button id="stop" disabled>End Conversation</button>
<p>Urdu, Roman Urdu, Hindi or English میں بات کریں۔</p>
<div id="transcript"></div>

<script>
let ws, stream, ctx, processor, source;
let playing = new Set();
let nextTime = 0;

const status = document.getElementById("status");
const transcript = document.getElementById("transcript");

function stopAudio() {
  playing.forEach(n => { try { n.stop(); } catch(e) {} });
  playing.clear();
  nextTime = ctx ? ctx.currentTime : 0;
}

function playAudio(b64) {
  let raw = atob(b64);
  let bytes = new Uint8Array(raw.length);
  for(let i=0;i<raw.length;i++) bytes[i]=raw.charCodeAt(i);

  let view = new DataView(bytes.buffer);
  let samples = new Float32Array(bytes.length/2);
  for(let i=0;i<samples.length;i++)
    samples[i] = view.getInt16(i*2,true)/32768;

  let buffer = ctx.createBuffer(1,samples.length,24000);
  buffer.copyToChannel(samples,0);

  let node = ctx.createBufferSource();
  node.buffer = buffer;
  node.connect(ctx.destination);

  let when = Math.max(ctx.currentTime+0.02,nextTime);
  node.start(when);
  nextTime = when + buffer.duration;

  playing.add(node);
  node.onended = () => playing.delete(node);
}

function downsample(input, rate) {
  if(rate === 16000) return input;
  let ratio = rate/16000;
  let output = new Float32Array(Math.floor(input.length/ratio));

  for(let i=0;i<output.length;i++) {
    let start = Math.floor(i*ratio);
    let end = Math.min(Math.floor((i+1)*ratio),input.length);
    let sum = 0;
    for(let j=start;j<end;j++) sum += input[j];
    output[i] = sum/Math.max(1,end-start);
  }
  return output;
}

function encodePCM(samples) {
  let buffer = new ArrayBuffer(samples.length*2);
  let view = new DataView(buffer);

  for(let i=0;i<samples.length;i++) {
    let s = Math.max(-1,Math.min(1,samples[i]));
    view.setInt16(i*2,s<0?s*32768:s*32767,true);
  }

  let bytes = new Uint8Array(buffer);
  let binary = "";
  for(let i=0;i<bytes.length;i++)
    binary += String.fromCharCode(bytes[i]);

  return btoa(binary);
}

async function cleanup() {
  if(processor) processor.disconnect();
  if(source) source.disconnect();
  if(stream) stream.getTracks().forEach(t=>t.stop());
  if(ctx) {
    stopAudio();
    await ctx.close();
  }
  if(ws) ws.close();

  processor = source = stream = ctx = ws = null;
  document.getElementById("start").disabled = false;
  document.getElementById("stop").disabled = true;
  status.textContent = "Disconnected";
}

document.getElementById("start").onclick = async () => {
 try {
  status.textContent = "Connecting...";
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(protocol + "//" + location.host + "/ws");

  await new Promise((resolve,reject)=>{
    ws.onopen = resolve;
    ws.onerror = reject;
  });

  ws.onmessage = event => {
    const msg = JSON.parse(event.data);

    if(msg.type === "ready") status.textContent = "Connected — speak now";
    if(msg.type === "audio") playAudio(msg.data);
    if(msg.type === "interrupted") {
      stopAudio();
      status.textContent = "Listening to you...";
    }
    if(msg.type === "text") {
      transcript.textContent += "\\n" + msg.text;
    }
    if(msg.type === "error") {
      status.textContent = "Error: " + msg.message;
    }
  };

  stream = await navigator.mediaDevices.getUserMedia({
    audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}
  });

  ctx = new AudioContext();
  await ctx.resume();

  source = ctx.createMediaStreamSource(stream);
  processor = ctx.createScriptProcessor(2048,1,1);

  processor.onaudioprocess = event => {
    if(!ws || ws.readyState !== WebSocket.OPEN) return;

    let input = event.inputBuffer.getChannelData(0);
    let samples = downsample(input,ctx.sampleRate);
    ws.send(JSON.stringify({
      type:"audio",
      data:encodePCM(samples)
    }));
  };

  source.connect(processor);
  processor.connect(ctx.destination);

  document.getElementById("start").disabled = true;
  document.getElementById("stop").disabled = false;

 } catch(e) {
  status.textContent = "Error: " + e.message;
  await cleanup();
 }
};

document.getElementById("stop").onclick = cleanup;
</script>
</body>
</html>
"""

@app.get("/")
async def home():
    return {"status": "Tahir AI Live Voice backend running"}

@app.get("/health")
async def health():
    return {"ok": True, "model": MODEL}

@app.get("/voice", response_class=HTMLResponse)
async def voice():
    return PAGE

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    key = os.getenv("GEMINI_API_KEY")
    if not key:
        await ws.send_json({
            "type":"error",
            "message":"GEMINI_API_KEY missing in Render"
        })
        await ws.close()
        return

    client = genai.Client(
        api_key=key,
        http_options={"api_version":"v1beta"}
    )

    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=(
            "You are Tahir AI, a friendly personal assistant. "
            "Understand and speak Urdu, Roman Urdu, Hindi and English. "
            "Reply in the language the user speaks."
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig()
    )

    try:
        async with client.aio.live.connect(
            model=MODEL,
            config=config
        ) as session:

            await ws.send_json({"type":"ready"})

            async def send_audio():
                while True:
                    msg = await ws.receive_json()
                    if msg.get("type") == "audio":
                        audio = base64.b64decode(msg["data"])
                        await session.send_realtime_input(
                            audio=types.Blob(
                                data=audio,
                                mime_type="audio/pcm;rate=16000"
                            )
                        )

            async def receive_audio():
                async for response in session.receive():
                    content = response.server_content

                    if content and content.interrupted:
                        await ws.send_json({"type":"interrupted"})

                    if response.data:
                        encoded = base64.b64encode(
                            response.data
                        ).decode("ascii")
                        await ws.send_json({
                            "type":"audio",
                            "data":encoded
                        })

                    if content and content.output_transcription:
                        text = content.output_transcription.text
                        if text:
                            await ws.send_json({
                                "type":"text",
                                "text":text
                            })

            tasks = [
                asyncio.create_task(send_audio()),
                asyncio.create_task(receive_audio())
            ]

            done, pending = await asyncio.wait(
                tasks,
                return_when=asyncio.FIRST_COMPLETED
            )

            for task in pending:
                task.cancel()

            await asyncio.gather(*pending,return_exceptions=True)

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await ws.send_json({
                "type":"error",
                "message":str(e)[:250]
            })
        except Exception:
            pass
    finally:
        try:
            await ws.close()
        except Exception:
            pass
