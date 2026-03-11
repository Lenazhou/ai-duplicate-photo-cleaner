# AI Duplicate Photo Cleaner

AI-powered intelligent duplicate photo detection and cleanup tool using perceptual hashing.

## Features

- 🔍 **Smart Detection**: Uses perceptual hashing (pHash) to find visually similar images
- 🤖 **AI-Powered**: Machine learning-based similarity threshold optimization
- 📁 **Batch Processing**: Process entire directories recursively
- 🖼️ **Multiple Formats**: Supports JPG, PNG, GIF, BMP, WebP, TIFF
- ⚡ **Fast & Efficient**: Multi-threaded processing with progress tracking
- 🛡️ **Safe Operations**: Preview mode before actual deletion
- 📊 **Detailed Reports**: JSON/CSV export of duplicate groups

## Installation

```bash
# Clone the repository
git clone git@github.com:Lenazhou/ai-duplicate-photo-cleaner.git
cd ai-duplicate-photo-cleaner

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
# Scan a directory for duplicates
python photo_cleaner.py /path/to/photos

# With custom similarity threshold (0-100, default: 90)
python photo_cleaner.py /path/to/photos --threshold 85

# Preview mode (no deletion)
python photo_cleaner.py /path/to/photos --dry-run

# Move duplicates to a folder instead of deleting
python photo_cleaner.py /path/to/photos --move-to ./duplicates
```

### Advanced Options

```bash
# Recursive scan with specific formats
python photo_cleaner.py /path/to/photos --recursive --formats jpg,png

# Export report to JSON
python photo_cleaner.py /path/to/photos --export-json report.json

# Keep the highest resolution image in each duplicate group
python photo_cleaner.py /path/to/photos --keep-highest-res

# Use AI-optimized threshold
python photo_cleaner.py /path/to/photos --ai-optimize
```

## How It Works

1. **Image Hashing**: Each image is converted to a perceptual hash (pHash) that captures visual features
2. **Similarity Comparison**: Hamming distance between hashes determines image similarity
3. **Grouping**: Images with similarity above threshold are grouped as duplicates
4. **Smart Selection**: AI helps determine the best image to keep based on quality metrics

## Algorithm

- **Perceptual Hash (pHash)**: 64-bit hash based on DCT (Discrete Cosine Transform)
- **Similarity Metric**: Hamming distance normalized to 0-100 scale
- **Clustering**: Hierarchical clustering for grouping similar images

## License

MIT License - see LICENSE file for details.
