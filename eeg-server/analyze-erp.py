import pandas as pd
import matplotlib.pyplot as plt

# --- Analysis Configuration ---
CSV_FILENAME = 'eeg_recording.csv'
# The start of the marker string that signals the event of interest
MARKER_PREFIX = 'image-shown' 
# Which channel's data to plot. Use 'Channel_1', 'Channel_2', etc.
CHANNEL_TO_PLOT = 'Channel_5'
# Time window for each epoch, in seconds, relative to the marker
EPOCH_START_SECONDS = -0.2  # Start 200ms before the marker
EPOCH_END_SECONDS = 0.8     # End 800ms after the marker
# The sampling rate of your EEG stream (must match the streamer)
SAMPLING_RATE_HZ = 250      

def analyze_eeg_data():
    """
    Reads the recorded CSV, epochs the data around specified markers,
    calculates the ERP, and plots the result.
    """
    print(f"Analyzing data from '{CSV_FILENAME}'...")
    try:
        df = pd.read_csv(CSV_FILENAME)
    except FileNotFoundError:
        print(f"Error: The file '{CSV_FILENAME}' was not found. Did you run the recording script first?")
        return

    # --- 1. Separate EEG data from markers ---
    # Markers are in rows where EEG channels are null (NaN)
    markers = df[df['Marker'].notna()].copy()
    # EEG data is in rows where the Marker column is null (NaN)
    eeg_data = df[df['Marker'].isna()].drop(columns=['Marker']).copy()
    
    # Convert timestamp columns to a numeric type for calculations
    eeg_data['Timestamp'] = pd.to_numeric(eeg_data['Timestamp'])
    markers['Timestamp'] = pd.to_numeric(markers['Timestamp'])
    
    print(f"Loaded {len(eeg_data)} EEG samples and {len(markers)} markers.")

    # --- 2. Find all events of interest ---
    events_of_interest = markers[markers['Marker'].str.startswith(MARKER_PREFIX)]
    num_events = len(events_of_interest)
    if num_events == 0:
        print(f"Error: No markers found with prefix '{MARKER_PREFIX}'. Cannot perform analysis.")
        return
    print(f"Found {num_events} events of interest.")

    # --- 3. Epoching the data ---
    all_epochs = []
    for event_timestamp in events_of_interest['Timestamp']:
        # Define the time window for this specific epoch
        start_time = event_timestamp + EPOCH_START_SECONDS
        end_time = event_timestamp + EPOCH_END_SECONDS
        
        # Select the EEG data that falls within this window
        epoch_df = eeg_data[(eeg_data['Timestamp'] >= start_time) & (eeg_data['Timestamp'] <= end_time)]
        
        # Ensure epochs are of a consistent length for averaging
        expected_samples = int((EPOCH_END_SECONDS - EPOCH_START_SECONDS) * SAMPLING_RATE_HZ)
        if len(epoch_df) >= expected_samples:
            # Trim to the exact length and select the channel we want to plot
            epoch_data = epoch_df[CHANNEL_TO_PLOT].head(expected_samples).values
            all_epochs.append(epoch_data)

    if not all_epochs:
        print("Could not extract any valid epochs. Check timestamps and sampling rate.")
        return
    print(f"Successfully extracted {len(all_epochs)} epochs.")

    # --- 4. Averaging to calculate the ERP ---
    # Create a DataFrame from the list of epochs (each column is a trial)
    epochs_df = pd.DataFrame(all_epochs).transpose()
    
    # Calculate the mean across all trials (axis=1) to get the ERP waveform
    erp_waveform = epochs_df.mean(axis=1)

    # --- 5. Plotting the result ---
    # Create a time axis for the plot (in seconds)
    time_axis = pd.to_timedelta(range(len(erp_waveform)), unit='s') / pd.to_timedelta(1/SAMPLING_RATE_HZ, unit='s') * (1/SAMPLING_RATE_HZ) + EPOCH_START_SECONDS

    plt.figure(figsize=(12, 7))
    plt.plot(time_axis, erp_waveform, linewidth=2, label=f"ERP on {CHANNEL_TO_PLOT}")
    plt.axvline(x=0, color='r', linestyle='--', label='Stimulus Onset (Marker)') # Vertical line at time 0
    plt.axhline(y=0, color='k', linestyle='-', linewidth=0.5) # Horizontal line at 0 microvolts
    plt.xlabel("Time (seconds)")
    plt.ylabel("Voltage (µV) - arbitrary units")
    plt.title(f"Event-Related Potential (ERP) - Averaged over {len(all_epochs)} trials")
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == '__main__':
    analyze_eeg_data()