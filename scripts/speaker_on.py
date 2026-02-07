from time import sleep
import subprocess

proc = subprocess.Popen(
    ["aplay", "/home/pi/sg1_v4/soundfx/inaudible.wav"],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

sleep(1)

proc.terminate()
