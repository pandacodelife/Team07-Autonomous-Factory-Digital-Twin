# Run the application

The final shared release is documented in the [root README](../../README.md).

The earlier two-machine reference prototype can still be run from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r members/Raed_Shabana/requirements.txt
$env:PYTHONPATH = 'members/Raed_Shabana/src'
.\.venv\Scripts\python.exe -m unittest discover -s members/Raed_Shabana/tests -v
.\.venv\Scripts\python.exe -m uvicorn factory.api:local_app --factory --host 127.0.0.1 --port 8000
```

The C# client for this prototype is described in [ScadaHmi/README.md](ScadaHmi/README.md). Stop the final application before using the same port.
