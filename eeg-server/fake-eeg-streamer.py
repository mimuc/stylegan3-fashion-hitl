import time
import random
from pylsl import StreamInfo, StreamOutlet

def run_fake_streamer():
    """
    Creates and runs a fake 8-channel EEG LSL stream.
    This simulates a real EEG device for testing purposes.
    """
    print("Creating a fake EEG stream...")

    # Define the stream's metadata
    # (Name, Type, Channel Count, Sampling Rate, Data Format, Source ID)
    info = StreamInfo('FakeEEG', 'EEG', 8, 250, 'float32', 'myuid34234')

    # Add channel names (optional but good practice)
    channels = info.desc().append_child("channels")
    channel_labels = ["C3", "C4", "Cz", "Pz", "O1", "O2", "Fp1", "Fp2"]
    for label in channel_labels:
        ch = channels.append_child("channel")
        ch.append_child_value("label", label)
        ch.append_child_value("unit", "microvolts")
        ch.append_child_value("type", "EEG")

    # Create the LSL outlet to stream the data
    outlet = StreamOutlet(info)

    print("Now streaming data...")
    while True:
        try:
            # Generate a sample of 8 random float values
            eeg_sample = [random.uniform(-50.0, 50.0) for _ in range(8)]
            
            # Push the sample into the LSL stream
            outlet.push_sample(eeg_sample)
            
            # Wait for a short duration to simulate the sampling rate (250Hz -> 1/250s = 0.004s)
            time.sleep(0.004)
        except KeyboardInterrupt:
            print("Stopping the stream.")
            break

if __name__ == '__main__':
    run_fake_streamer()