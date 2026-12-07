# ECU Test Framework

A Python framework starter for automotive ECU and vehicle integration testing. It provides protocol value objects, communication interfaces, safety checks, trace adapters, reporting helpers, configuration examples, and pytest integration points.

## Project layout

- `automotive/` contains CAN, UDS, safety policy, and evidence primitives.
- `core/communication/` contains DoIP and extension points for SSH, SOME/IP, and serial transports.
- `core/traces/` and `core/reporting/` contain trace and report interfaces.
- `configs/` contains ECU, bench, and configuration-schema examples.
- `tests/` is for the framework's automated tests; `examples/` contains runnable usage examples.
- `legacy/` preserves older sender scripts for reference.

## Install and run

From the `ecu_test_framework/` directory, install the package in an environment with Python 3.10 or later:

```shell
python -m pip install -e .
```

Run the example with pytest:

```shell
python -m pytest examples/test_example_1.py
```

The framework's core modules use the Python standard library. The included test example requires pytest. Optional reporting or hardware adapters may require project-selected plugins and vendor tools.

## DoIP sender

`core/communication/doip_client_sender.py` provides `DoipClientSender`. Configure the ECU and tester logical addresses, connect to the ECU, send raw UDS request bytes, receive the response, and disconnect. The module uses a plain TCP socket and does not perform discovery or TLS.

## Safety and evidence

`automotive.SafetyPolicy` defaults to observe-only. Simulated writes and controlled physical writes require explicit modes; controlled writes also require a vehicle identifier, a change ticket, and an allowlisted service. This is a guardrail, not an authorization system. Keep bench interlocks and project safety procedures in place.

`automotive.EvidenceRecorder` writes per-run JSONL records with a SHA-256 hash chain. Do not record credentials or other secrets in evidence details.

## Configuration

`examples/target.yaml` is a generic YAML example. `configs/schema/ecu_config.schema.py` provides lightweight standard-library validation for ECU settings. The example uses a loopback address and does not connect to hardware.
