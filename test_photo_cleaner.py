#!/usr/bin/env python3
"""
Unit tests for photo_cleaner.py
"""

import unittest
import os
import tempfile
import shutil
from PIL import Image
import numpy as np

from photo_cleaner import PhotoCleaner, SUPPORTED_FORMATS


class TestPhotoCleaner(unittest.TestCase):
    """Test cases for PhotoCleaner class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cleaner = PhotoCleaner(threshold=90)
        self.test_dir = tempfile.mkdtemp()
        
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.test_dir, ignore_errors=True)
    
    def create_test_image(self, filename, size=(100, 100), color=(255, 0, 0)):
        """Create a test image file."""
        path = os.path.join(self.test_dir, filename)
        img = Image.new('RGB', size, color)
        img.save(path)
        return path
    
    def test_get_image_hash(self):
        """Test image hash calculation."""
        img_path = self.create_test_image('test.jpg')
        hash_value = self.cleaner.get_image_hash(img_path)
        
        self.assertIsNotNone(hash_value)
        self.assertIsInstance(hash_value, str)
        self.assertEqual(len(hash_value), 16)  # 64-bit hash in hex
    
    def test_scan_directory(self):
        """Test directory scanning."""
        # Create test images
        self.create_test_image('img1.jpg')
        self.create_test_image('img2.png')
        self.create_test_image('not_image.txt')
        
        # Create subdirectory
        subdir = os.path.join(self.test_dir, 'subdir')
        os.makedirs(subdir)
        self.create_test_image('subdir/img3.jpg')
        
        images = self.cleaner.scan_directory(self.test_dir, recursive=True)
        
        self.assertEqual(len(images), 3)
        self.assertTrue(all(img.endswith(tuple(SUPPORTED_FORMATS)) for img in images))
    
    def test_similarity_score_identical(self):
        """Test similarity score for identical images."""
        img_path = self.create_test_image('test.jpg')
        hash1 = self.cleaner.get_image_hash(img_path)
        hash2 = self.cleaner.get_image_hash(img_path)
        
        similarity = self.cleaner.similarity_score(hash1, hash2)
        self.assertEqual(similarity, 100.0)
    
    def test_similarity_score_different(self):
        """Test similarity score for different images."""
        img1 = self.create_test_image('img1.jpg', color=(255, 0, 0))
        img2 = self.create_test_image('img2.jpg', color=(0, 255, 0))
        
        hash1 = self.cleaner.get_image_hash(img1)
        hash2 = self.cleaner.get_image_hash(img2)
        
        similarity = self.cleaner.similarity_score(hash1, hash2)
        self.assertLess(similarity, 100.0)
    
    def test_hamming_distance(self):
        """Test Hamming distance calculation."""
        # Same hash should have distance 0
        hash1 = "ffffffffffffffff"
        hash2 = "ffffffffffffffff"
        self.assertEqual(self.cleaner.hamming_distance(hash1, hash2), 0)
        
        # Different hashes
        hash3 = "0000000000000000"
        self.assertGreater(self.cleaner.hamming_distance(hash1, hash3), 0)
    
    def test_find_duplicates(self):
        """Test duplicate detection."""
        # Create identical images (same content, different names)
        img1 = self.create_test_image('dup1.jpg', color=(100, 100, 100))
        img2 = self.create_test_image('dup2.jpg', color=(100, 100, 100))
        img3 = self.create_test_image('unique.jpg', color=(200, 200, 200))
        
        # Calculate hashes
        self.cleaner.calculate_hashes([img1, img2, img3])
        
        # Find duplicates
        groups = self.cleaner.find_duplicates()
        
        # Should find one duplicate group
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]), 2)
    
    def test_select_best_image(self):
        """Test best image selection."""
        # Create images with different resolutions
        img_small = self.create_test_image('small.jpg', size=(100, 100))
        img_large = self.create_test_image('large.jpg', size=(200, 200))
        
        group = [img_small, img_large]
        best = self.cleaner.select_best_image(group)
        
        self.assertEqual(best, img_large)
    
    def test_get_image_resolution(self):
        """Test getting image resolution."""
        img_path = self.create_test_image('test.jpg', size=(800, 600))
        width, height = self.cleaner.get_image_resolution(img_path)
        
        self.assertEqual(width, 800)
        self.assertEqual(height, 600)


class TestCLI(unittest.TestCase):
    """Test command-line interface."""
    
    def test_threshold_validation(self):
        """Test threshold parameter validation."""
        # Valid threshold
        cleaner = PhotoCleaner(threshold=50)
        self.assertEqual(cleaner.threshold, 50)
        
        cleaner2 = PhotoCleaner(threshold=100)
        self.assertEqual(cleaner2.threshold, 100)


if __name__ == '__main__':
    unittest.main()
