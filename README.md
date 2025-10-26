# Gimbal Evaluation Video Generator

This project generates synthetic video sequences for testing and evaluating gimbal tracking systems. The generated videos simulate realistic target motion with proper perspective scaling as seen by a camera mounted at a fixed distance from a display screen.

## Features

- **Two-phase video generation:**
  - Phase 1: Target video plays at center position (stationary)
  - Phase 2: Target image oscillates with realistic arc motion
- **Perspective scaling:** Targets appear smaller at center and larger at edges
- **Configurable parameters:** Camera distance, target size, angular speed
- **Reference marker:** Red circle at lower center of target for precise tracking
- **Anti-cropping:** Automatically adjusts motion range to prevent target clipping

## Files

- `generate_video.py` - Main script for generating evaluation videos
- `get_target.py` - Utility to extract last frame from video files
- `target_trim.mp4` - Source video for Phase 1 (stationary target)
- `target.jpg` - Source image for Phase 2 (moving target)

## Usage

1. Ensure you have the required target files:
   - `target_trim.mp4` - Video to play during stationary phase
   - `target.jpg` - Image to use during motion phase

2. Configure parameters in `generate_video.py`:
   ```python
   D_mm = 200.0                    # Camera distance (mm)
   target_size_mm = 100.0          # Target width (mm)
   omega_rad_s = 0.5               # Angular speed (rad/s)
   cycles = 3                      # Number of oscillation cycles
   ref_circle_rad = 20             # Reference circle radius (pixels)
   ```

3. Run the script:
   ```bash
   python generate_video.py
   ```

4. Output video will be saved as: `eval_vid_{distance}mm_{size}_{speed}.mp4`

## Requirements

- Python 3.x
- OpenCV (`cv2`)
- NumPy

## Parameters

- **Camera Distance (D_mm):** Distance from camera to screen in millimeters
- **Target Size (target_size_mm):** Width of target in millimeters (height calculated from aspect ratio)
- **Angular Speed (omega_rad_s):** Speed of oscillation in radians per second
- **Cycles:** Number of complete oscillations (center→edge→center→edge→center)
- **Reference Circle:** Red marker for tracking reference, scales with perspective

## Output

The generated video contains:
1. **Phase 1:** Target video playing at center with perspective scaling
2. **Phase 2:** Target image oscillating horizontally with:
   - Realistic arc motion as seen by fixed camera
   - Proper perspective scaling (smaller at center, larger at edges)
   - Red reference circle for tracking accuracy measurement

Perfect for testing gimbal tracking algorithms, camera stabilization systems, and computer vision applications.