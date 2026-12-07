"""Small pytest example that exercises a framework value object."""

from automotive import CanFrame

# Dummy
def test_status_frame_value():
    frame = CanFrame(arbitration_id=0x180, data=b"\x01\x02")

    assert frame.arbitration_id == 0x180
    assert frame.data == b"\x01\x02"
