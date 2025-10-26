"""
Red rectangle oscillating across a 24" 1080p screen.
The target moves along an arc seen by a camera 200 mm in front,
with constant angular speed ω (rad/s) and correct perspective scaling.

You specify:
  - angular speed (omega_rad_s)
  - number of cycles (center→+edge→center→–edge→center)

Output: arc_motion_cycles.mp4
"""

import math
import cv2
import numpy as np
import os

# ------------------------------------------------------------
# Adjustable parameters
# ------------------------------------------------------------
diag_in = 24.0                  # monitor diagonal (inches)
aspect_w, aspect_h = 16, 9      # aspect ratio
res_w, res_h = 1920, 1080       # resolution (pixels)
D_mm = 200.0                    # camera distance (mm)

omega_rad_s = 0.5               # angular speed (rad/s)
cycles = 3                      # number of full oscillations
fps = 60                        # frames per second
target_size_mm = 100.0           # target width in mm (height will be calculated to maintain aspect ratio)
ref_circle_rad = 20              # radius of red reference circle in pixels
motion_mode = "constant_omega_bounce"  # "constant_omega_bounce" or "sinusoidal"
outfile = f"eval_vid_{D_mm:.0f}mm_{target_size_mm:.0f}_{omega_rad_s:.1f}.mp4"

# Target media files
target_video_file = "target_trim.mp4"
target_image_file = "target.jpg"

# ------------------------------------------------------------
# Derived monitor geometry
# ------------------------------------------------------------
inch_to_mm = 25.4
diag_mm = diag_in * inch_to_mm
k = diag_mm / math.sqrt(aspect_w**2 + aspect_h**2)
W_mm = k * aspect_w
H_mm = k * aspect_h
px_per_mm_x = res_w / W_mm
px_per_mm_y = res_h / H_mm

# Angular range limits (initial calculation)
theta_max_screen = math.atan((W_mm/2) / D_mm)
R_mm = math.sqrt((W_mm/2)**2 + D_mm**2)

# We need to load target dimensions first to calculate proper limits
# (This will be updated after loading target files)

# Load target media files
# Load target video
target_video_cap = cv2.VideoCapture(target_video_file)
if not target_video_cap.isOpened():
    print(f"Error: Could not open target video file '{target_video_file}'")
    exit(1)

target_video_frames = int(target_video_cap.get(cv2.CAP_PROP_FRAME_COUNT))
target_video_fps = target_video_cap.get(cv2.CAP_PROP_FPS)
print(f"Target video: {target_video_frames} frames at {target_video_fps:.1f} fps")

# Load target image
if not os.path.exists(target_image_file):
    print(f"Error: Target image file '{target_image_file}' not found")
    exit(1)

target_image = cv2.imread(target_image_file)
if target_image is None:
    print(f"Error: Could not load target image '{target_image_file}'")
    exit(1)

print(f"Target image loaded: {target_image.shape[1]}x{target_image.shape[0]} pixels")

# Calculate target dimensions maintaining aspect ratio
# For video, get dimensions from first frame
target_video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
ret, first_frame = target_video_cap.read()
if not ret:
    print("Error: Could not read first frame from target video")
    exit(1)

video_aspect_ratio = first_frame.shape[1] / first_frame.shape[0]  # width/height
video_height_mm = target_size_mm / video_aspect_ratio

# For image
image_aspect_ratio = target_image.shape[1] / target_image.shape[0]  # width/height  
image_height_mm = target_size_mm / image_aspect_ratio

print(f"Video target size: {target_size_mm:.1f} x {video_height_mm:.1f} mm")
print(f"Image target size: {target_size_mm:.1f} x {image_height_mm:.1f} mm")

# Calculate adjusted angular limits to prevent target cropping
# At the edges, targets are larger due to perspective scaling: scale = D_mm / (R_mm * cos(theta))
# We need to ensure: target_width * scale / 2 + screen_edge <= screen_width / 2
# This gives us: target_width * D_mm / (2 * R_mm * cos(theta)) <= (W_mm/2) - D_mm * tan(theta)

# Use the larger target (image) for conservative calculation
max_target_width_mm = target_size_mm
max_target_height_mm = max(video_height_mm, image_height_mm)

# Iteratively find the maximum safe angle
def find_safe_theta_max(target_width_mm, target_height_mm):
    """Find maximum angle where target won't be cropped"""
    # Start with screen limit and reduce until target fits
    theta_test = theta_max_screen
    tolerance = 0.001  # 1 milliradian tolerance
    
    while theta_test > 0.1:  # minimum reasonable angle
        # Calculate scale at this angle
        Zc = R_mm * math.cos(theta_test)
        scale = D_mm / Zc
        
        # Calculate target pixel size at this angle
        target_w_px = target_width_mm * scale * px_per_mm_x
        target_h_px = target_height_mm * scale * px_per_mm_y
        
        # Calculate position at this angle
        x_screen_mm = D_mm * math.tan(theta_test)
        x_px_center = (x_screen_mm + W_mm/2) * px_per_mm_x
        
        # Check if target fits within screen bounds (with small margin)
        margin_px = 5  # 5 pixel margin
        x1 = x_px_center - target_w_px/2
        x2 = x_px_center + target_w_px/2
        y1 = res_h/2 - target_h_px/2
        y2 = res_h/2 + target_h_px/2
        
        if (x1 >= margin_px and x2 <= res_w - margin_px and 
            y1 >= margin_px and y2 <= res_h - margin_px):
            # Target fits, this angle is safe
            break
            
        # Reduce angle and try again
        theta_test -= tolerance
    
    return theta_test

theta_max = find_safe_theta_max(max_target_width_mm, max_target_height_mm)
theta_min = -theta_max

print(f"Adjusted theta range for target size: ±{math.degrees(theta_max):.2f}° (was ±{math.degrees(theta_max_screen):.2f}°)")

# Phase 1: Video plays at center (duration based on video length)
video_duration_s = target_video_frames / fps  # Use our output fps, not source fps
video_phase_frames = target_video_frames

# Phase 2: Image oscillates (original motion duration)  
cycle_period = 4 * theta_max / omega_rad_s  # seconds per cycle
motion_duration_s = cycles * cycle_period
motion_phase_frames = int(round(fps * motion_duration_s))

# Total duration
total_frames = video_phase_frames + motion_phase_frames
total_duration_s = video_duration_s + motion_duration_s

print(f"\nPhase 1 (Video at center): {video_phase_frames} frames ({video_duration_s:.3f} s)")
print(f"Phase 2 (Image oscillating): {motion_phase_frames} frames ({motion_duration_s:.3f} s)")
print(f"Total: {total_frames} frames ({total_duration_s:.3f} s)")
print(f"ω = {omega_rad_s:.3f} rad/s")
print(f"Theta range = ±{math.degrees(theta_max):.2f}°")

# ------------------------------------------------------------
# Angular motion functions
# ------------------------------------------------------------
def theta_constant_omega_bounce(t):
    """Constant angular velocity between edges, bouncing instantly at edges."""
    period = 4 * theta_max / omega_rad_s
    frac = (t / period) % 1.0
    # Shift the triangle wave to start at center (0) instead of edge
    # Original: tri = 4.0 * abs(frac - 0.5) - 1.0  starts at edge (+1)
    # Modified: start at center (0), go to +edge, back to center, to -edge, back to center
    if frac < 0.25:  # 0 to +theta_max
        tri = 4.0 * frac
    elif frac < 0.75:  # +theta_max to -theta_max
        tri = 2.0 - 4.0 * frac
    else:  # -theta_max to 0
        tri = 4.0 * frac - 4.0
    return theta_max * tri

def theta_sinusoidal(t):
    """Smooth sinusoidal oscillation reaching ±θ_max, starting at center."""
    period = 4 * theta_max / omega_rad_s
    freq_hz = 1.0 / period
    # sin(0) = 0, so it naturally starts at center
    return theta_max * math.sin(2 * math.pi * freq_hz * t)

theta_of_t = theta_constant_omega_bounce if motion_mode == "constant_omega_bounce" else theta_sinusoidal

# ------------------------------------------------------------
# Video writer
# ------------------------------------------------------------
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(outfile, fourcc, fps, (res_w, res_h))

y_px_center = (H_mm / 2) * px_per_mm_y

# Helper function to resize and place target on frame
def place_target_on_frame(frame, target_img, x_center_px, y_center_px, width_mm, height_mm, scale=1.0):
    """Place target image on frame at specified position with proper scaling"""
    # Calculate pixel dimensions
    target_w_px = int(round(width_mm * scale * px_per_mm_x))
    target_h_px = int(round(height_mm * scale * px_per_mm_y))
    target_w_px = max(1, target_w_px)
    target_h_px = max(1, target_h_px)
    
    # Resize target image
    target_resized = cv2.resize(target_img, (target_w_px, target_h_px))
    
    # Calculate position
    x1 = int(round(x_center_px - target_w_px/2))
    y1 = int(round(y_center_px - target_h_px/2))
    x2 = x1 + target_w_px
    y2 = y1 + target_h_px
    
    # Place target on frame
    if x1 >= 0 and y1 >= 0 and x2 <= res_w and y2 <= res_h:
        frame[y1:y2, x1:x2] = target_resized
    else:
        # Handle partial visibility (crop target if needed)
        src_x1 = max(0, -x1)
        src_y1 = max(0, -y1)
        src_x2 = target_w_px - max(0, x2 - res_w)
        src_y2 = target_h_px - max(0, y2 - res_h)
        
        dst_x1 = max(0, x1)
        dst_y1 = max(0, y1)
        dst_x2 = min(res_w, x2)
        dst_y2 = min(res_h, y2)
        
        if src_x2 > src_x1 and src_y2 > src_y1 and dst_x2 > dst_x1 and dst_y2 > dst_y1:
            frame[dst_y1:dst_y2, dst_x1:dst_x2] = target_resized[src_y1:src_y2, src_x1:src_x2]
    
    # Add red reference circle at the lower center of the target
    # Position at lower center (75% down from top of target)
    circle_y = int(round(y_center_px + target_h_px * 0.25))  # 25% below center = lower center
    circle_center = (int(round(x_center_px)), circle_y)
    
    # Scale circle radius with perspective (same scaling as target)
    scaled_radius = int(round(ref_circle_rad * scale))
    scaled_radius = max(1, scaled_radius)  # Ensure minimum size of 1 pixel
    
    cv2.circle(frame, circle_center, scaled_radius, (0, 0, 255), thickness=-1)  # Red filled circle

# ------------------------------------------------------------
# Render frames
# ------------------------------------------------------------
for i in range(total_frames):
    frame = np.zeros((res_h, res_w, 3), dtype=np.uint8)
    
    if i < video_phase_frames:
        # Phase 1: Video playing at center
        video_frame_idx = i % target_video_frames  # Loop video if needed
        target_video_cap.set(cv2.CAP_PROP_POS_FRAMES, video_frame_idx)
        ret, video_frame = target_video_cap.read()
        
        if ret:
            # Position at center with same perspective scaling as moving target at center
            # At center: theta = 0, so Zc = R_mm * cos(0) = R_mm
            # Scale = D_mm / Zc = D_mm / R_mm
            theta_center = 0.0
            Zc_center = R_mm * math.cos(theta_center)  # = R_mm since cos(0) = 1
            scale_center = D_mm / Zc_center
            
            x_center_px = res_w / 2
            y_center_px = res_h / 2
            place_target_on_frame(frame, video_frame, x_center_px, y_center_px, 
                                 target_size_mm, video_height_mm, scale=scale_center)
    else:
        # Phase 2: Image oscillating with motion
        motion_frame = i - video_phase_frames
        t = motion_frame / fps
        theta = theta_of_t(t)
        theta = max(theta_min, min(theta_max, theta))

        # Projected x (mm)
        x_screen_mm = D_mm * math.tan(theta)

        # Perspective scaling (smaller at center)
        Zc = R_mm * math.cos(theta)
        scale = D_mm / Zc

        x_px_center = (x_screen_mm + W_mm/2) * px_per_mm_x
        y_px_center = res_h / 2
        
        place_target_on_frame(frame, target_image, x_px_center, y_px_center,
                             target_size_mm, image_height_mm, scale=scale)
    
    writer.write(frame)

writer.release()
target_video_cap.release()

# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------
print(f"\nSaved: {outfile}")
print(f"Monitor: {W_mm:.1f} × {H_mm:.1f} mm  |  Pixel pitch: {W_mm/res_w:.4f} mm/px")
print(f"Total frames: {total_frames}  |  Duration: {total_duration_s:.3f} s")

