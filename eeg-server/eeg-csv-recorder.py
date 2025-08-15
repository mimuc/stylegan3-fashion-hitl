import csv
import time
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from pylsl import StreamInlet, resolve_stream

# --- Configuration ---
CSV_FILENAME = 'eeg_recording.csv'
# Define the column headers for your CSV file. This must match the EEG stream's channel count + 2 (for Timestamp and Marker)
# We assume an 8-channel stream here.
NUM_CHANNELS = 8
CSV_HEADER = ['Timestamp'] + [f'Channel_{i+1}' for i in range(NUM_CHANNELS)] + ['Marker']

# --- Global Variables ---
eeg_inlet = None
# Use a thread-safe lock for writing to the CSV file to prevent conflicts
csv_lock = threading.Lock()

# Open the file and write the header once
try:
    csv_file = open(CSV_FILENAME, 'w', newline='')
    writer = csv.writer(csv_file)
    writer.writerow(CSV_HEADER)
    print(f"CSV file '{CSV_FILENAME}' created and header written.")
except IOError as e:
    print(f"Error opening file: {e}")
    exit()

# --- Background EEG Recording Task ---
def record_eeg_data():
    """This function runs in a separate thread to continuously pull and save EEG data."""
    global eeg_inlet
    while True:
        if eeg_inlet:
            try:
                # Pull a sample from the EEG stream with a timeout
                sample, timestamp = eeg_inlet.pull_sample(timeout=1.0)
                if sample:
                    # Acquire lock to safely write to the file
                    with csv_lock:
                        # Write the EEG data row. The 'Marker' column is empty.
                        writer.writerow([timestamp] + sample + [''])
            except Exception as e:
                print(f"Error pulling EEG data: {e}")
                time.sleep(1) # Wait a bit before retrying
        else:
            # If no stream is connected, wait a bit before checking again
            time.sleep(1)

# --- Flask Web Server for Markers ---
app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from your React front end

@app.route('/marker', methods=['POST'])
def handle_marker():
    """Receives a marker from the front end and writes it to the CSV."""
    data = request.json
    marker_string = data.get('marker')
    if marker_string:
        # Get a high-resolution timestamp for the marker
        timestamp = time.time()
        # Create a row with empty values for EEG channels
        marker_row = [timestamp] + [''] * NUM_CHANNELS + [marker_string]
        # Acquire lock to safely write to the file
        with csv_lock:
            writer.writerow(marker_row)
        print(f"Marker received and written: {marker_string}")
        return jsonify(status="success", marker_sent=marker_string)
    return jsonify(status="error", message="Invalid request"), 400

# --- Main Execution Logic ---
def main():
    global eeg_inlet

    # 1. Start the background thread for EEG recording
    eeg_thread = threading.Thread(target=record_eeg_data, daemon=True)
    eeg_thread.start()
    print("EEG recording thread started.")

    # 2. Look for the EEG stream and connect to it
    print("Looking for an EEG stream...")
    while eeg_inlet is None:
        streams = resolve_stream('type', 'EEG', timeout=2)
        if streams:
            print(f"Found EEG stream '{streams[0].name()}'... connecting.")
            eeg_inlet = StreamInlet(streams[0])
            # Check channel count
            if eeg_inlet.channel_count != NUM_CHANNELS:
                print(f"Warning: Stream has {eeg_inlet.channel_count} channels, but script is configured for {NUM_CHANNELS}.")
        else:
            print("No EEG stream found yet. Retrying...")

    # 3. Start the Flask web server to listen for markers
    print("Starting marker server on http://localhost:5000")
    try:
        app.run(port=5000)
    finally:
        # 4. Clean up when the server is stopped (e.g., by Ctrl+C)
        csv_file.close()
        print("Recording stopped and CSV file closed.")

if __name__ == '__main__':
    main()