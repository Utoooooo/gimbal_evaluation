"""
Extract the last frame from target_trim.mp4 and save it as target.jpg
"""

import cv2
import os

def extract_last_frame(video_path, output_path):
    """
    Extract the last frame from a video file and save it as an image.
    
    Args:
        video_path (str): Path to the input video file
        output_path (str): Path where the last frame will be saved
    """
    # Check if video file exists
    if not os.path.exists(video_path):
        print(f"Error: Video file '{video_path}' not found!")
        return False
    
    # Open the video file
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Error: Could not open video file '{video_path}'")
        return False
    
    # Get total number of frames
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Total frames in video: {total_frames}")
    
    # Set the position to the last frame (frame numbering starts from 0)
    cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames - 1)
    
    # Read the last frame
    ret, last_frame = cap.read()
    
    if ret:
        # Save the last frame as an image
        success = cv2.imwrite(output_path, last_frame)
        if success:
            print(f"Successfully saved last frame to '{output_path}'")
            print(f"Frame dimensions: {last_frame.shape[1]} x {last_frame.shape[0]} pixels")
        else:
            print(f"Error: Could not save image to '{output_path}'")
    else:
        print("Error: Could not read the last frame from the video")
    
    # Release the video capture object
    cap.release()
    
    return ret and success if ret else False

if __name__ == "__main__":
    # Define file paths
    video_file = "target_trim.mp4"
    output_file = "target.jpg"
    
    # Extract and save the last frame
    success = extract_last_frame(video_file, output_file)
    
    if success:
        print("Operation completed successfully!")
    else:
        print("Operation failed!")
