import os
import glob
import pandas as pd
import matplotlib.pyplot as plt

# =============================================================================
# --- Configuration Block ---
# All user-adjustable settings are here.
# =============================================================================

# 1. --- File and Folder Paths ---
# IMPORTANT: Make sure this path points to the folder containing your CSV files.
DATA_FOLDER = "/Users/ravilidrisov/Desktop/scripts/sensitivity and accuracy test"
# Subfolder where individual plots will be saved (will be created if it doesn't exist)
PLOTS_OUTPUT_FOLDER = os.path.join(DATA_FOLDER, "plots")
# The filename of the CSV to be used as a universal reference on all plots.
REFERENCE_FILENAME = "target_reference_wall_no_telescope_sw350_data_20250806_163144.csv"

# 2. --- Plot Appearance Settings ---
PLOT_STYLE = {
    # Main data line (Column 2)
    "primary_color": "royalblue",
    "primary_linewidth": 2.0,
    "primary_ylim": (0, 11000),
    #"primary_ylim": (-50, 3500),
    #"primary_ylim": (705, 735),
    # Reference line (from the reference file)
    "reference_color": "black",
    "reference_style": "-",
    "reference_alpha": 0.7,
    # Secondary data line (Column 3)
    "secondary_color": "firebrick",
    "secondary_style": "--",
    "secondary_linewidth": 1.2,
    # Secondary Y-axis fixed range
    "secondary_ylim": (-0.5, 5.5),
    # Plot fonts
    "font_title": 20,
    "font_axis_labels": 16,
    "font_legend": 16,
    "font_ticks": 16
}


# =============================================================================
# --- Core Script Logic ---
# (Usually no need to edit below this line)
# =============================================================================

def load_reference_data(folder_path, filename):
    """Loads the universal reference data from a specified CSV file."""
    reference_filepath = os.path.join(folder_path, filename)
    if not os.path.exists(reference_filepath):
        print(f"Warning: Reference file '{filename}' not found. No universal reference will be plotted.")
        return None, None

    try:
        ref_df = pd.read_csv(reference_filepath)
        if ref_df.shape[1] >= 2:
            print(f"Using '{filename}' as the universal reference.")
            return ref_df.iloc[:, 0], ref_df.iloc[:, 1]  # (x_values, y_values)
        else:
            print(f"Warning: Reference file '{filename}' has less than 2 columns. Cannot use as reference.")
            return None, None
    except Exception as e:
        print(f"Error loading reference file '{filename}': {e}. No universal reference will be plotted.")
        return None, None


def create_plot_for_file(file_path, output_folder, ref_x, ref_y):
    """Reads a single CSV file and generates a styled plot."""
    filename = os.path.basename(file_path)
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        print(f"Error reading {filename}: {e}. Skipping this file.")
        return

    if df.shape[1] < 3:
        print(f"Skipping {filename} (requires at least 3 columns, found {df.shape[1]}).")
        return

    # --- Assign data to descriptive variables ---
    x_values = df.iloc[:, 0]
    primary_y = df.iloc[:, 1]
    secondary_y = df.iloc[:, 2]

    x_label, y1_label, y2_label = df.columns[0], df.columns[1], df.columns[2]

    # --- Plotting Setup ---
    fig, ax1 = plt.subplots(figsize=(12, 7))
    ax2 = ax1.twinx()

    # --- Plot 1: Primary Data (Column 2) ---
    ax1.plot(x_values, primary_y, label=y1_label, color=PLOT_STYLE["primary_color"],
             linewidth=PLOT_STYLE["primary_linewidth"])

    # --- Plot 2: Universal Reference Data (if available) ---
    if ref_x is not None and ref_y is not None:
        ax1.plot(ref_x, ref_y, label='White wall reference (ppmm)', color=PLOT_STYLE["reference_color"],
                 linestyle=PLOT_STYLE["reference_style"], alpha=PLOT_STYLE["reference_alpha"])

    # --- Plot 3: Secondary Data (Column 3) ---
    ax2.plot(x_values, secondary_y, label=f'{y2_label} (a.u.)', color=PLOT_STYLE["secondary_color"],
             linestyle=PLOT_STYLE["secondary_style"], linewidth=PLOT_STYLE["secondary_linewidth"])

    # --- Formatting and Labels ---
    # Title
    title = filename.replace('.csv', '').split('_sw350')[0]
    ax1.set_title(title, fontsize=PLOT_STYLE["font_title"], pad=20, weight='bold')

    # Axes labels and colors
    ax1.set_xlabel(x_label, fontsize=PLOT_STYLE["font_axis_labels"])
    ax1.set_ylabel(y1_label, color=PLOT_STYLE["primary_color"], fontsize=PLOT_STYLE["font_axis_labels"])
    ax2.set_ylabel(f'{y2_label} (a.u.)', color=PLOT_STYLE["secondary_color"], fontsize=PLOT_STYLE["font_axis_labels"])

    # --- Tick styling and size ---
    ax1.tick_params(axis='y', labelcolor=PLOT_STYLE["primary_color"], labelsize=PLOT_STYLE["font_ticks"])
    ax2.tick_params(axis='y', labelcolor=PLOT_STYLE["secondary_color"], labelsize=PLOT_STYLE["font_ticks"])
    ax1.tick_params(axis='x', labelsize=PLOT_STYLE["font_ticks"]) # Apply size to x-axis ticks

    # Set fixed Y-limit for the axes
    ax1.set_ylim(PLOT_STYLE["primary_ylim"])
    ax2.set_ylim(PLOT_STYLE["secondary_ylim"])

    # Add a grid for better readability
    ax1.grid(True, which='both', linestyle='--', linewidth=0.5, alpha=0.7)

    # --- Add Average Value and Detection Percentage Text --- MODIFIED SECTION
    if not primary_y.empty:
        average_value_ppmm = primary_y.mean()
        # Calculate the percentage of non-zero concentration values
        non_zero_count = (primary_y != 0).sum()
        total_count = len(primary_y)
        detection_percentage = (non_zero_count / total_count) * 100 if total_count > 0 else 0

        # Add the average value text
        ax1.text(0.98, 0.98, f'Avg: {average_value_ppmm:.2f} ppmm',
                 transform=ax1.transAxes, fontsize=11, color=PLOT_STYLE["primary_color"],
                 ha='right', va='top', bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))

        # Add the detection percentage text
        ax1.text(0.98, 0.92, f'Detections: {detection_percentage:.1f}%',
                 transform=ax1.transAxes, fontsize=11, color=PLOT_STYLE["primary_color"],
                 ha='right', va='top', bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))

    # --- Legend ---
    # Combine legends from both axes into one
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=PLOT_STYLE["font_legend"])

    # --- Save and Close Plot ---
    plt.tight_layout()
    output_filepath = os.path.join(output_folder, f"{title}_plot.png")
    plt.savefig(output_filepath, format="png", dpi=300)
    plt.close(fig)  # Important to free up memory in a loop

    print(f"Plot saved: {os.path.basename(output_filepath)}")


def main():
    """Main function to run the plotting script."""
    print(f"Starting plot generation from folder: '{DATA_FOLDER}'")

    # Create the output folder if it doesn't exist
    os.makedirs(PLOTS_OUTPUT_FOLDER, exist_ok=True)

    # Find all CSV files in the data folder
    csv_files = glob.glob(os.path.join(DATA_FOLDER, "*.csv"))
    if not csv_files:
        print(f"No CSV files found in '{DATA_FOLDER}'. Please check the path.")
        return

    # Load the universal reference data once
    universal_ref_x, universal_ref_y = load_reference_data(DATA_FOLDER, REFERENCE_FILENAME)

    print("-" * 50)
    print(f"Found {len(csv_files)} CSV files. Generating individual plots...")

    # Process each file
    for file_path in csv_files:
        create_plot_for_file(file_path, PLOTS_OUTPUT_FOLDER, universal_ref_x, universal_ref_y)

    print("-" * 50)
    print("All plots generated and saved successfully!")


if __name__ == "__main__":
    main()
