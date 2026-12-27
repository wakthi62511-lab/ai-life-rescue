import importlib.util, pathlib, socket
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("oc",root/"backend/ollama_client.py")
oc=importlib.util.module_from_spec(spec); spec.loader.exec_module(oc)
# no network: block sockets, all calls still return
orig=socket.socket
socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError("network!"))
try:
    assert oc.status()["available"] is False and oc.status()["models"]==[]
    assert oc.pick_model() is None and oc.pick_model(requested="llama3.2:3b") is None
    assert oc.generate("hi") is None and list(oc.generate_stream("hi"))==[]
    assert oc.warmup() is False and oc.config_summary()["cloud_only"] is True
    assert "cloud" in oc.friendly_error(oc.OllamaError()).lower()
finally:
    socket.socket=orig
for rel in ["backend/ollama_client.py","backend/phase3.py","backend/v11.py","backend/v113.py","frontend/app.js"]:
    t=(root/rel).read_text()
    assert "11434" not in t and "ollama pull" not in t and "ollama.com/download" not in t, rel
    assert "Install Ollama" not in t and "Download Ollama" not in t, rel
print("cloudonly tests pass")
