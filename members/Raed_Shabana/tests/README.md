# Member prototype tests

These tests cover the earlier two-station reference prototype, API, replay, worker utilization, history and exports. Run from the repository root:

```powershell
$env:PYTHONPATH = 'members/Raed_Shabana/src'
python -m unittest discover -s members/Raed_Shabana/tests -v
```

The final application uses the [shared suite](../../../tests/README.md).
