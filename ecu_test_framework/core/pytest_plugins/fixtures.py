"""Reusable pytest fixtures can be declared here as transports are integrated."""

# Keep hardware-opening fixtures opt-in. Importing this module must not connect
# to a bench or ECU as a side effect.
