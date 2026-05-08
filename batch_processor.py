import os
import glob
from datetime import datetime
from predictor import Predictor
from image_processor import ImageProcessor
from config import TEST_IMAGES_DIR, RESULT_LOG_FILE, IMAGE_EXTENSIONS, GESTURE_LABELS


class BatchProcessor:
    """Batch image gesture recognition processor"""

    def __init__(self, image_dir=TEST_IMAGES_DIR, output_log=RESULT_LOG_FILE):
        """
        Args:
            image_dir: Directory containing images to process
            output_log: Path to the result log file
        """
        self.image_dir = image_dir
        self.output_log = output_log
        self.predictor = Predictor()
        self.processor = ImageProcessor()

    def get_image_files(self):
        """Scan the directory for all supported image formats

        Returns:
            list: Sorted list of image file paths
        """
        files = []
        normalized_paths = set()
        for ext in IMAGE_EXTENSIONS:
            pattern = os.path.join(self.image_dir, f"*{ext}")
            for path in glob.glob(pattern):
                normalized = os.path.normcase(os.path.normpath(path))
                if normalized not in normalized_paths:
                    normalized_paths.add(normalized)
                    files.append(path)
        return sorted(files)

    def process_all(self):
        """Process all images and output the log

        Returns:
            list[dict]: Recognition result for each image
        """
        image_files = self.get_image_files()

        if not image_files:
            print(f"No image files found in {self.image_dir}")
            return []

        print(f"Found {len(image_files)} images, starting processing...")
        results = []

        for i, image_path in enumerate(image_files, 1):
            filename = os.path.basename(image_path)
            try:
                # Run through the image processing pipeline (demonstrates ImageProcessor usage)
                self.processor.process_pipeline(image_path)
                # Perform gesture prediction
                gesture_name, confidence = self.predictor.predict(image_path)
                result = {
                    "filename": filename,
                    "prediction": gesture_name,
                    "label": GESTURE_LABELS.get(gesture_name, gesture_name),
                    "confidence": confidence,
                }
            except Exception as e:
                result = {
                    "filename": filename,
                    "prediction": "error",
                    "label": f"Processing failed: {e}",
                    "confidence": 0.0,
                }

            results.append(result)
            print(f"  [{i}/{len(image_files)}] {filename}: "
                  f"{result['label']} - {result['confidence']:.2%}")

        self.write_log(results)
        success = sum(1 for r in results if r["prediction"] != "unknown"
                      and r["prediction"] != "error")
        print(f"\nProcessing complete: {len(results)} images, "
              f"successfully recognized {success}/{len(results)} "
              f"({success/len(results):.1%})")
        print(f"Results written to: {self.output_log}")

        return results

    def write_log(self, results):
        """Write recognition results to the log file

        Args:
            results: Result list returned by process_all()
        """
        with open(self.output_log, "w", encoding="utf-8") as f:
            f.write("=" * 50 + "\n")
            f.write("Gesture Recognition Batch Processing Results\n")
            f.write(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Image directory: {self.image_dir}\n")
            f.write(f"Total: {len(results)} images\n")
            f.write("=" * 50 + "\n\n")

            for r in results:
                f.write(f"{r['filename']}: {r['prediction']} - "
                        f"{r['confidence']:.4f}\n")

            f.write("\n" + "=" * 50 + "\n")
            success = sum(1 for r in results if r["prediction"] != "unknown"
                          and r["prediction"] != "error")
            f.write(f"Successfully recognized: {success}/{len(results)} "
                    f"({success/len(results):.1%})\n")

    def close(self):
        """Release resources"""
        self.predictor.close()
