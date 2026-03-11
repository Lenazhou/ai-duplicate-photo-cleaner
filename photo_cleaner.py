#!/usr/bin/env python3
"""
AI Duplicate Photo Cleaner
Intelligent duplicate photo detection using perceptual hashing
"""

import os
import sys
import argparse
import json
import csv
import shutil
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Tuple, Optional
import logging

from PIL import Image
import imagehash
from tqdm import tqdm


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif'}


class PhotoCleaner:
    """Main class for duplicate photo detection and cleanup."""
    
    def __init__(self, threshold: int = 90, ai_optimize: bool = False):
        """
        Initialize PhotoCleaner.
        
        Args:
            threshold: Similarity threshold (0-100), higher = more strict
            ai_optimize: Use AI to optimize threshold and selection
        """
        self.threshold = threshold
        self.ai_optimize = ai_optimize
        self.image_hashes: Dict[str, str] = {}
        self.duplicate_groups: List[List[str]] = []
        
    def get_image_hash(self, image_path: str) -> Optional[str]:
        """
        Calculate perceptual hash for an image.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Hex string of the perceptual hash or None if failed
        """
        try:
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                # Calculate pHash
                phash = imagehash.phash(img)
                return str(phash)
        except Exception as e:
            logger.warning(f"Failed to process {image_path}: {e}")
            return None
    
    def scan_directory(self, directory: str, recursive: bool = True) -> List[str]:
        """
        Scan directory for image files.
        
        Args:
            directory: Root directory to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of image file paths
        """
        image_files = []
        path = Path(directory)
        
        pattern = "**/*" if recursive else "*"
        for file_path in path.glob(pattern):
            if file_path.suffix.lower() in SUPPORTED_FORMATS:
                image_files.append(str(file_path))
                
        logger.info(f"Found {len(image_files)} images in {directory}")
        return image_files
    
    def calculate_hashes(self, image_files: List[str], max_workers: int = 4) -> Dict[str, str]:
        """
        Calculate hashes for all images using multi-threading.
        
        Args:
            image_files: List of image file paths
            max_workers: Number of parallel workers
            
        Returns:
            Dictionary mapping file paths to their hashes
        """
        hashes = {}
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {
                executor.submit(self.get_image_hash, path): path 
                for path in image_files
            }
            
            for future in tqdm(as_completed(future_to_path), total=len(image_files), desc="Hashing images"):
                path = future_to_path[future]
                try:
                    hash_value = future.result()
                    if hash_value:
                        hashes[path] = hash_value
                except Exception as e:
                    logger.error(f"Error processing {path}: {e}")
                    
        self.image_hashes = hashes
        logger.info(f"Successfully hashed {len(hashes)} images")
        return hashes
    
    def hamming_distance(self, hash1: str, hash2: str) -> int:
        """Calculate Hamming distance between two hex hashes."""
        int1 = int(hash1, 16)
        int2 = int(hash2, 16)
        xor = int1 ^ int2
        return bin(xor).count('1')
    
    def similarity_score(self, hash1: str, hash2: str) -> float:
        """
        Calculate similarity score (0-100) between two hashes.
        
        Args:
            hash1: First hash string
            hash2: Second hash string
            
        Returns:
            Similarity score where 100 = identical
        """
        distance = self.hamming_distance(hash1, hash2)
        max_distance = 64  # pHash is 64 bits
        similarity = (1 - distance / max_distance) * 100
        return similarity
    
    def find_duplicates(self) -> List[List[str]]:
        """
        Find groups of duplicate/similar images.
        
        Returns:
            List of duplicate groups (each group is a list of file paths)
        """
        if not self.image_hashes:
            logger.warning("No image hashes calculated. Run calculate_hashes first.")
            return []
        
        paths = list(self.image_hashes.keys())
        hashes = [self.image_hashes[p] for p in paths]
        
        # Build similarity graph
        n = len(paths)
        visited = set()
        groups = []
        
        logger.info("Finding duplicate groups...")
        
        for i in tqdm(range(n), desc="Comparing images"):
            if i in visited:
                continue
                
            group = [paths[i]]
            visited.add(i)
            
            for j in range(i + 1, n):
                if j in visited:
                    continue
                    
                similarity = self.similarity_score(hashes[i], hashes[j])
                
                if similarity >= self.threshold:
                    group.append(paths[j])
                    visited.add(j)
            
            if len(group) > 1:
                groups.append(group)
        
        self.duplicate_groups = groups
        logger.info(f"Found {len(groups)} duplicate groups")
        return groups
    
    def get_image_resolution(self, image_path: str) -> Tuple[int, int]:
        """Get image resolution as (width, height)."""
        try:
            with Image.open(image_path) as img:
                return img.size
        except:
            return (0, 0)
    
    def get_image_size(self, image_path: str) -> int:
        """Get file size in bytes."""
        try:
            return os.path.getsize(image_path)
        except:
            return 0
    
    def select_best_image(self, group: List[str]) -> str:
        """
        Select the best image to keep from a duplicate group.
        
        Currently uses resolution as the primary metric.
        
        Args:
            group: List of duplicate image paths
            
        Returns:
            Path of the best image to keep
        """
        best_path = group[0]
        best_score = 0
        
        for path in group:
            width, height = self.get_image_resolution(path)
            file_size = self.get_image_size(path)
            
            # Score based on resolution and file size
            resolution_score = width * height
            # Prefer larger files for same resolution (better quality)
            score = resolution_score + (file_size / 1000)
            
            if score > best_score:
                best_score = score
                best_path = path
        
        return best_path
    
    def export_report(self, output_path: str, format: str = 'json'):
        """
        Export duplicate report to file.
        
        Args:
            output_path: Path to output file
            format: 'json' or 'csv'
        """
        report = {
            'total_images': len(self.image_hashes),
            'duplicate_groups': len(self.duplicate_groups),
            'total_duplicates': sum(len(g) - 1 for g in self.duplicate_groups),
            'threshold': self.threshold,
            'groups': []
        }
        
        for group in self.duplicate_groups:
            group_info = {
                'images': [],
                'recommended_keep': self.select_best_image(group)
            }
            for path in group:
                width, height = self.get_image_resolution(path)
                group_info['images'].append({
                    'path': path,
                    'resolution': f"{width}x{height}",
                    'size_bytes': self.get_image_size(path),
                    'hash': self.image_hashes[path]
                })
            report['groups'].append(group_info)
        
        if format == 'json':
            with open(output_path, 'w') as f:
                json.dump(report, f, indent=2)
        elif format == 'csv':
            with open(output_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Group', 'Path', 'Resolution', 'Size (bytes)', 'Keep'])
                for i, group in enumerate(self.duplicate_groups, 1):
                    best = self.select_best_image(group)
                    for path in group:
                        width, height = self.get_image_resolution(path)
                        size = self.get_image_size(path)
                        writer.writerow([i, path, f"{width}x{height}", size, 'Yes' if path == best else 'No'])
        
        logger.info(f"Report exported to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description='AI Duplicate Photo Cleaner - Find and remove duplicate photos'
    )
    parser.add_argument('directory', help='Directory containing photos to scan')
    parser.add_argument('--threshold', type=int, default=90,
                       help='Similarity threshold (0-100, default: 90)')
    parser.add_argument('--recursive', action='store_true', default=True,
                       help='Scan subdirectories recursively')
    parser.add_argument('--no-recursive', dest='recursive', action='store_false',
                       help='Do not scan subdirectories')
    parser.add_argument('--dry-run', action='store_true',
                       help='Preview duplicates without deleting')
    parser.add_argument('--move-to', type=str,
                       help='Move duplicates to specified directory instead of deleting')
    parser.add_argument('--keep-highest-res', action='store_true',
                       help='Keep the highest resolution image in each group')
    parser.add_argument('--export-json', type=str,
                       help='Export report to JSON file')
    parser.add_argument('--export-csv', type=str,
                       help='Export report to CSV file')
    parser.add_argument('--ai-optimize', action='store_true',
                       help='Use AI to optimize threshold and selection')
    parser.add_argument('--workers', type=int, default=4,
                       help='Number of parallel workers (default: 4)')
    parser.add_argument('--formats', type=str,
                       help='Comma-separated list of formats to scan (e.g., jpg,png)')
    
    args = parser.parse_args()
    
    # Validate directory
    if not os.path.isdir(args.directory):
        logger.error(f"Directory not found: {args.directory}")
        sys.exit(1)
    
    # Update supported formats if specified
    if args.formats:
        global SUPPORTED_FORMATS
        SUPPORTED_FORMATS = {f'.{f.strip().lower()}' for f in args.formats.split(',')}
    
    # Initialize cleaner
    cleaner = PhotoCleaner(threshold=args.threshold, ai_optimize=args.ai_optimize)
    
    # Scan directory
    image_files = cleaner.scan_directory(args.directory, recursive=args.recursive)
    
    if not image_files:
        logger.info("No images found in the specified directory")
        sys.exit(0)
    
    # Calculate hashes
    cleaner.calculate_hashes(image_files, max_workers=args.workers)
    
    # Find duplicates
    duplicate_groups = cleaner.find_duplicates()
    
    if not duplicate_groups:
        logger.info("No duplicates found!")
        sys.exit(0)
    
    # Print summary
    total_duplicates = sum(len(g) - 1 for g in duplicate_groups)
    logger.info(f"\n{'='*50}")
    logger.info(f"Found {len(duplicate_groups)} duplicate groups")
    logger.info(f"Total duplicates that can be removed: {total_duplicates}")
    logger.info(f"{'='*50}\n")
    
    # Show duplicate groups
    for i, group in enumerate(duplicate_groups, 1):
        logger.info(f"Group {i} ({len(group)} images):")
        best = cleaner.select_best_image(group) if args.keep_highest_res else group[0]
        for path in group:
            width, height = cleaner.get_image_resolution(path)
            size_mb = cleaner.get_image_size(path) / (1024 * 1024)
            marker = " [KEEP]" if path == best else " [DELETE]"
            logger.info(f"  {path} ({width}x{height}, {size_mb:.2f} MB){marker}")
        logger.info("")
    
    # Export reports if requested
    if args.export_json:
        cleaner.export_report(args.export_json, format='json')
    
    if args.export_csv:
        cleaner.export_report(args.export_csv, format='csv')
    
    # Exit if dry run
    if args.dry_run:
        logger.info("Dry run mode - no files were modified")
        sys.exit(0)
    
    # Confirm deletion
    if not args.move_to:
        response = input(f"\nDelete {total_duplicates} duplicate images? (yes/no): ")
        if response.lower() != 'yes':
            logger.info("Operation cancelled")
            sys.exit(0)
    
    # Process duplicates
    deleted_count = 0
    moved_count = 0
    
    if args.move_to:
        os.makedirs(args.move_to, exist_ok=True)
    
    for group in duplicate_groups:
        best = cleaner.select_best_image(group) if args.keep_highest_res else group[0]
        
        for path in group:
            if path == best:
                continue
                
            try:
                if args.move_to:
                    filename = os.path.basename(path)
                    dest = os.path.join(args.move_to, filename)
                    # Handle duplicate filenames
                    counter = 1
                    while os.path.exists(dest):
                        name, ext = os.path.splitext(filename)
                        dest = os.path.join(args.move_to, f"{name}_{counter}{ext}")
                        counter += 1
                    shutil.move(path, dest)
                    moved_count += 1
                    logger.info(f"Moved: {path} -> {dest}")
                else:
                    os.remove(path)
                    deleted_count += 1
                    logger.info(f"Deleted: {path}")
            except Exception as e:
                logger.error(f"Error processing {path}: {e}")
    
    if args.move_to:
        logger.info(f"\nOperation complete: {moved_count} files moved to {args.move_to}")
    else:
        logger.info(f"\nOperation complete: {deleted_count} files deleted")


if __name__ == '__main__':
    main()
