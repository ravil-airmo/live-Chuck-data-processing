#!/usr/bin/env python3
"""
UDP Viewer with real-time plotting of SW350 data.
- Primary y-axis: concentration (ppmm)
- Secondary y-axis: light_intensity
- Displays current sampling frequency (Hz) in the plot title
- Shows latest status, laser, and error flags in a boxed inset inside the plot
- Optional `--scale` to fix concentration axis max; dynamic otherwise
"""
import socket
import argparse
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
import time
import csv
from datetime import datetime

# Parse command-line arguments
parser = argparse.ArgumentParser(description='Live SW350 UDP viewer')
parser.add_argument('--port', type=int, default=5005, help='UDP port to listen on')
parser.add_argument('--scale', type=float, default=200,
                    help='Max concentration (ppmm) for fixed y-axis; omit for dynamic scaling')
args = parser.parse_args()

# UDP configuration
UDP_IP = ''                          # listen on all interfaces
UDP_PORT = args.port                # use provided port

# Data buffers
max_points = 200
times = []
concs = []
lights = []
statuses = []
lasers = []
errors = []
packet_times = []

# Set up socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))
sock.setblocking(False)
print(f"Listening on UDP port {UDP_PORT}...")

# Set up plot
fig, ax1 = plt.subplots()
ax2 = ax1.twinx()
line_conc, = ax1.plot([], [], label='Concentration (ppmm)', linewidth=3)
line_light, = ax2.plot([], [], linestyle='--', label='Light Intensity', color='black')

# Box text container
txt_box = None

# Configure axes
ax1.set_xlabel('Time (s)')
ax1.set_ylabel('Concentration (ppmm)')
if args.scale is not None:
    ax1.set_ylim(0, args.scale)
ax2.set_ylabel('Light Intensity')

# Legend
lines = [line_conc, line_light]
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, loc='upper left')

start_time = None

saved_samples = 0
max_save_samples = 600
save_filename = datetime.now().strftime("cell3_target_white_cardboard_no_telescope_sw350_data_%Y%m%d_%H%M%S.csv")
save_file = open(save_filename, 'w', newline='')
csv_writer = csv.writer(save_file)
csv_writer.writerow(['Time (s)', 'Concentration (ppmm)', 'Light Intensity', 'Status', 'Laser', 'Error'])


def animate(frame):
    global start_time, txt_box
    # receive data
    try:
        data, addr = sock.recvfrom(1024)
        text = data.decode().strip()
        parts = text.split(',')
        t_ns = int(parts[0])
        conc = float(parts[1])
        light = float(parts[2])
        status = parts[3]
        laser = parts[4]
        error_flag = parts[5]
        t_s = t_ns / 1e9
        if start_time is None:
            start_time = t_s
        rel_t = t_s - start_time

        # append buffers
        times.append(rel_t)
        concs.append(conc)
        lights.append(light)
        statuses.append(status)
        lasers.append(laser)
        errors.append(error_flag)
        packet_times.append(time.time())

        global saved_samples

        # Save to CSV
        if saved_samples < max_save_samples:
            csv_writer.writerow([rel_t, conc, light, status, laser, error_flag])
            saved_samples += 1
            if saved_samples == max_save_samples:
                print(f"Saved {max_save_samples} samples to {save_filename}")
                save_file.close()

        # trim buffers
        times[:] = times[-max_points:]
        concs[:] = concs[-max_points:]
        lights[:] = lights[-max_points:]
        statuses[:] = statuses[-max_points:]
        lasers[:] = lasers[-max_points:]
        errors[:] = errors[-max_points:]
        packet_times[:] = packet_times[-max_points:]
    except BlockingIOError:
        pass

    # update data lines
    line_conc.set_data(times, concs)
    line_light.set_data(times, lights)

    # update axes
    ax1.relim()
    if args.scale is None:
        ax1.autoscale_view()
    else:
        ax1.set_ylim(0, args.scale)
    ax2.relim()
    ax2.autoscale_view()

    # remove old box
    if txt_box:
        txt_box.remove()

    # compute sampling frequency
    if len(packet_times) > 1:
        intervals = np.diff(packet_times)
        freq = 1.0 / np.mean(intervals)
    else:
        freq = 0.0
    ax1.set_title(f'SW350 Live Data - Sampling: {freq:.1f} Hz')

    # display latest flags in a box
    if statuses:
        latest = f"Status: {statuses[-1]}\nLaser: {lasers[-1]}\nError: {errors[-1]}"
    else:
        latest = "Status: -\nLaser: -\nError: -"
    txt_box = ax1.text(
        0.98, 0.95, latest,
        transform=ax1.transAxes,
        horizontalalignment='right',
        verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.7)
    )

    return [line_conc, line_light, txt_box]

# Run animation
ani = animation.FuncAnimation(fig, animate, interval=100, cache_frame_data=False)
plt.show()

