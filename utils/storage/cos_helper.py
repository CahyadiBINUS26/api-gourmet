import uuid
import logging
import re
from pathlib import Path
from typing import List, Tuple, Optional
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import ValidationError
from urllib.parse import urlparse

from config.settings import cos_client, bucket_endpoint, bucket_name


logger = logging.getLogger(__name__)


class COSUploadProductImageHelper:
    """Helper class for Cloud Object Storage operations."""
    
    ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    DEFAULT_MAX_SIZE_MB = 5
    
    def __init__(self, max_size_mb: int = DEFAULT_MAX_SIZE_MB):
        self.max_size_mb = max_size_mb
        self.max_size_bytes = max_size_mb * 1024 * 1024
    
    def validate_image(self, image: UploadedFile) -> None:
        """
        Validate image file size and extension.
        
        Args:
            image: Uploaded image file
            
        Raises:
            ValidationError: If validation fails
        """
        # Validate file size
        if image.size > self.max_size_bytes:
            raise ValidationError({
                "images": f"File too large (> {self.max_size_mb} MB): {image.name}"
            })
        
        # Validate file extension
        ext = Path(image.name).suffix.lower()
        if ext not in self.ALLOWED_IMAGE_EXTENSIONS:
            raise ValidationError({
                "images": f"Unsupported file type: {ext}. Allowed: {', '.join(self.ALLOWED_IMAGE_EXTENSIONS)}"
            })
    
    def sanitize_filename(self, name: str) -> str:
        """
        Sanitize a string to be safe for use in filenames.
        
        Args:
            name: The string to sanitize
            
        Returns:
            Sanitized string safe for filenames
        """
        # Remove special characters and replace spaces with hyphens
        sanitized = re.sub(r'[^a-zA-Z0-9\s-]', '', name)
        sanitized = re.sub(r'\s+', '-', sanitized.strip())
        # Limit length to avoid overly long filenames
        return sanitized[:50].lower()
    
    def generate_unique_key(self, original_filename: str, prefix: str = "products", product_name: Optional[str] = None) -> str:
        """
        Generate a unique key for the uploaded file.
        
        Args:
            original_filename: Original name of the uploaded file
            prefix: Prefix for the key (default: "products")
            product_name: Optional product name to include in filename
            
        Returns:
            Unique key for the file
        """
        ext = Path(original_filename).suffix.lower()
        unique_id = str(uuid.uuid4())
        
        if product_name:
            sanitized_name = self.sanitize_filename(product_name)
            return f"{prefix}/{unique_id}-{sanitized_name}{ext}"
        else:
            return f"{prefix}/{unique_id}{ext}"
    
    def upload_single_image(self, image: UploadedFile, key: Optional[str] = None, product_name: Optional[str] = None) -> str:
        """
        Upload a single image to COS.
        
        Args:
            image: Uploaded image file
            key: Optional custom key, if not provided will generate one
            product_name: Optional product name to include in filename
            
        Returns:
            The public URL of the uploaded image
            
        Raises:
            ValidationError: If upload fails
        """
        # Validate the image first
        self.validate_image(image)
        
        # Generate key if not provided
        if key is None:
            key = self.generate_unique_key(image.name, product_name=product_name)
        
        logger.info(f"Uploading image with key: {key}")
        logger.info(f"Product name: {product_name}")
        
        try:
            # Upload to COS
            cos_client.put_object(
                Bucket=bucket_name,
                Body=image,
                Key=key,
                ContentType=image.content_type
            )
            
            # Return the public URL
            image_url = f"{bucket_endpoint}/{key}"
            logger.info(f"Successfully uploaded image: {key}")
            logger.info(f"Generated URL: {image_url}")
            return image_url
            
        except Exception as e:
            logger.error(f"Failed to upload image {image.name}: {str(e)}")
            raise ValidationError({"images": f"Failed to upload image: {image.name}"}) from e
    
    def upload_multiple_images(self, images: List[UploadedFile], product_name: Optional[str] = None) -> List[Tuple[str, str]]:
        """
        Upload multiple images to COS.
        
        Args:
            images: List of uploaded image files
            product_name: Optional product name to include in filenames
            
        Returns:
            List of tuples containing (key, url) for each uploaded image
            
        Raises:
            ValidationError: If any upload fails
        """
        if not images:
            return []
        
        uploaded_files = []
        
        try:
            for image in images:
                key = self.generate_unique_key(image.name, product_name=product_name)
                url = self.upload_single_image(image, key, product_name)
                uploaded_files.append((key, url))
                
            logger.info(f"Successfully uploaded {len(images)} images")
            return uploaded_files
            
        except Exception as e:
            # Cleanup any uploaded files on failure
            self.cleanup_uploaded_files([key for key, _ in uploaded_files])
            raise e
    
    def delete_single_file(self, key: str) -> None:
        """
        Delete a single file from COS.
        
        Args:
            key: The key of the file to delete
        """
        try:
            cos_client.delete_object(Bucket=bucket_name, Key=key)
            logger.debug(f"Successfully deleted file: {key}")
        except Exception as e:
            logger.warning(f"Failed to delete file {key}: {str(e)}")

    def cleanup_uploaded_files(self, keys: List[str]) -> None:
        """
        Clean up multiple uploaded files from COS.
        
        Args:
            keys: List of keys to delete
        """
        if not keys:
            return
            
        logger.info(f"Cleaning up {len(keys)} uploaded files")
        for key in keys:
            self.delete_single_file(key)

    def _extract_key_from_url(self, image_url):
        """Extract the COS key from the full image URL."""
        if not image_url:
            return None
        try:
            parsed = urlparse(image_url)
            return parsed.path.lstrip('/')  # Remove leading slash
        except Exception:
            print(f"Warning: Could not extract key from URL: {image_url}")
            return None



# Convenience instance for common usage
cos_helper = COSUploadProductImageHelper()