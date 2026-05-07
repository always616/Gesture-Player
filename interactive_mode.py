from predictor import Predictor
from image_processor import ImageProcessor
from config import GESTURE_COMMANDS, GESTURE_LABELS, COMMAND_LABELS


class InteractiveMode:
    """Interactive gesture recognition mode (command-line)"""

    def __init__(self):
        self.predictor = Predictor()
        self.processor = ImageProcessor()

    def run(self):
        """Main loop: receive user input -> process image -> display result -> execute command"""
        print("=" * 50)
        print("Gesture-controlled Music Player - Interactive Mode")
        print("Enter an image path for gesture recognition. Results will trigger corresponding commands.")
        print("Enter q to quit.")
        print("=" * 50)
        print()

        while True:
            user_input = input("Enter image path: ").strip()

            if user_input.lower() == "q":
                print("Exiting interactive mode.")
                break

            if not user_input:
                continue

            try:
                self._process_image(user_input)
            except FileNotFoundError as e:
                print(f"  Error: {e}")
            except ValueError as e:
                print(f"  Error: {e}")
            except Exception as e:
                print(f"  Processing failed: {e}")

            print()

        self.predictor.close()

    def _process_image(self, image_path):
        """Process a single image: show processing steps + recognition + execute command"""
        # Show image processing steps
        print("\n[Image Processing]")
        info = self.processor.get_processing_info(image_path)
        print(f"  Original size: {info['original_size']}")
        print(f"  Resized to: {info['resized_size']}")
        print(f"  Grayscale: done (mean: {info['grayscale_mean']})")
        print(f"  Binarization (threshold=127): done (white ratio: {info['binary_white_ratio']})")
        print(f"  Normalization: pixel range {info['normalized_range']}")

        # Gesture recognition
        gesture_name, confidence = self.predictor.predict(image_path)
        label = GESTURE_LABELS.get(gesture_name, gesture_name)

        print(f"\n[Recognition Result]")
        print(f"  Gesture: {gesture_name} ({label})")
        print(f"  Confidence: {confidence:.2%}")

        # Execute corresponding command
        command = GESTURE_COMMANDS.get(gesture_name)
        if command:
            command_label = COMMAND_LABELS.get(command, command)
            print(f"\n[Execute Command]")
            print(f"  Command received: {command_label}")
        elif gesture_name == "unknown":
            print(f"\n[No Command] No valid gesture recognized")
