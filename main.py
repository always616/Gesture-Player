"""
Gesture_Music_Player - Main Entry Point

Usage:
    python main.py              # Launch GUI mode (default)
    python main.py --batch DIR  # Batch process gesture images in specified directory
    python main.py --interactive # Interactive command-line mode
"""

import sys
import argparse


def main():
    parser = argparse.ArgumentParser(
        description="Gesture-controlled Music Player - MediaPipe-based gesture recognition local music playback system")
    parser.add_argument(
        "--batch", type=str, metavar="DIR",
        help="Batch mode: recognize all gesture images in the specified directory, write results to result_log.txt")
    parser.add_argument(
        "--interactive", action="store_true",
        help="Interactive mode: input image paths for gesture recognition")
    args = parser.parse_args()

    if args.batch:
        from batch_processor import BatchProcessor
        bp = BatchProcessor(image_dir=args.batch)
        bp.process_all()
        bp.close()

    elif args.interactive:
        from interactive_mode import InteractiveMode
        im = InteractiveMode()
        im.run()

    else:
        from PyQt5.QtWidgets import QApplication
        from main_window import MainWindow

        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        window = MainWindow()
        window.show()
        sys.exit(app.exec_())


if __name__ == "__main__":
    main()
