import cv2
import numpy as np
from config import DEFAULT_TARGET_SIZE, DEFAULT_BINARIZE_THRESHOLD


class ImageProcessor:
    """Image preprocessor providing a complete image processing pipeline"""

    def __init__(self, target_size=DEFAULT_TARGET_SIZE):
        """
        Args:
            target_size: Target resize dimensions (width, height), default (28, 28)
        """
        self.target_size = target_size

    def read_image(self, image_path):
        """Read an image file and return a BGR numpy array

        Args:
            image_path: Path to the image file

        Returns:
            numpy.ndarray: BGR image

        Raises:
            FileNotFoundError: File does not exist
            ValueError: File cannot be decoded as an image
        """
        import os

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image file not found: {image_path}")

        image_data = np.fromfile(image_path, dtype=np.uint8)
        image = cv2.imdecode(image_data, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Cannot decode image file: {image_path}")
        return image

    def resize(self, image):
        """Resize the image to the target dimensions

        Args:
            image: Input image (numpy.ndarray)

        Returns:
            numpy.ndarray: Resized image
        """
        return cv2.resize(image, self.target_size, interpolation=cv2.INTER_AREA)

    def to_grayscale(self, image):
        """Convert a BGR image to grayscale

        Args:
            image: BGR image

        Returns:
            numpy.ndarray: Single-channel grayscale image
        """
        if len(image.shape) == 2:
            return image
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    def binarize(self, image, threshold=DEFAULT_BINARIZE_THRESHOLD):
        """Binarize the image: pixels > threshold become 255, otherwise 0

        Args:
            image: Grayscale image
            threshold: Binarization threshold, default 127

        Returns:
            numpy.ndarray: Binarized image
        """
        _, binary = cv2.threshold(image, threshold, 255, cv2.THRESH_BINARY)
        return binary

    def normalize(self, image):
        """Normalize pixel values from 0-255 to 0.0-1.0

        Args:
            image: Input image

        Returns:
            numpy.ndarray: float32 type, range [0.0, 1.0]
        """
        return image.astype(np.float32) / 255.0

    def process_pipeline(self, image_path):
        """Full processing pipeline: read -> resize -> grayscale -> binarize -> normalize

        Args:
            image_path: Path to the image file

        Returns:
            numpy.ndarray: Processed image (float32, 0.0-1.0)
        """
        image = self.read_image(image_path)
        image = self.resize(image)
        image = self.to_grayscale(image)
        image = self.binarize(image)
        image = self.normalize(image)
        return image

    def get_processing_info(self, image_path):
        """Get detailed info for each processing step, used for interactive mode display

        Args:
            image_path: Path to the image file

        Returns:
            dict: Information about each processing step result
        """
        original = self.read_image(image_path)
        resized = self.resize(original)
        gray = self.to_grayscale(resized)
        binary = self.binarize(gray)
        normalized = self.normalize(binary)

        return {
            "original_size": f"{original.shape[1]}x{original.shape[0]}",
            "resized_size": f"{resized.shape[1]}x{resized.shape[0]}",
            "grayscale_mean": f"{gray.mean():.1f}",
            "binary_white_ratio": f"{(binary > 0).sum() / binary.size:.1%}",
            "normalized_range": f"{normalized.min():.1f} - {normalized.max():.1f}",
            "result": normalized,
            }
