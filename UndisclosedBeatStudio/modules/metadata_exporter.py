"""
Metadata Exporter - Exports metadata for BeatStars, YouTube chapters, and descriptions.
"""

import csv
import os
import json
from datetime import datetime


class MetadataExporter:
    """Exports metadata in various formats for different platforms."""
    
    def __init__(self, settings):
        self.settings = settings
    
    def export_beatstars_csv(self, output_path, metadata):
        """
        Export BeatStars-compatible metadata CSV.
        
        Args:
            output_path: Path to save the CSV file
            metadata: Dict with keys: title, bpm, key, genre, mood, tags, duration
        """
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                "Title", "BPM", "Key", "Genre", "Sub Genre", "Mood",
                "Tags", "Duration", "Producer", "Year", "Description"
            ])
            
            producer = self.settings.get("producer_name", "")
            year = datetime.now().year
            
            writer.writerow([
                metadata.get("title", ""),
                metadata.get("bpm", ""),
                metadata.get("key", ""),
                metadata.get("genre", ""),
                metadata.get("sub_genre", ""),
                metadata.get("mood", ""),
                metadata.get("tags", ""),
                metadata.get("duration", ""),
                producer,
                year,
                metadata.get("description", ""),
            ])
        
        return output_path
    
    def export_beatstars_bulk_csv(self, output_path, metadata_list):
        """Export bulk BeatStars metadata for batch uploads."""
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            writer.writerow([
                "Title", "BPM", "Key", "Genre", "Sub Genre", "Mood",
                "Tags", "Duration", "Producer", "Year"
            ])
            
            producer = self.settings.get("producer_name", "")
            year = datetime.now().year
            
            for metadata in metadata_list:
                writer.writerow([
                    metadata.get("title", ""),
                    metadata.get("bpm", ""),
                    metadata.get("key", ""),
                    metadata.get("genre", ""),
                    metadata.get("sub_genre", ""),
                    metadata.get("mood", ""),
                    metadata.get("tags", ""),
                    metadata.get("duration", ""),
                    producer,
                    year,
                ])
        
        return output_path
    
    def generate_youtube_description(self, metadata):
        """Generate a full YouTube description from metadata."""
        producer = self.settings.get("producer_name", "")
        socials = self.settings.get("social_handles", {})
        
        title = metadata.get("title", "Untitled Beat")
        bpm = metadata.get("bpm", "???")
        key = metadata.get("key", "???")
        genre = metadata.get("genre", "Trap")
        mood = metadata.get("mood", "")
        tags = metadata.get("tags", "")
        chapters = metadata.get("chapters", "")
        
        year = datetime.now().year
        
        desc = f"""🎵 {title} | {genre} Type Beat {year}

Produced by {producer}

🔥 Purchase / Lease:
▸ BeatStars: [Link]
▸ Email: [Email]

📊 Beat Info:
▸ BPM: {bpm}
▸ Key: {key}
▸ Genre: {genre}
▸ Mood: {mood}
▸ Producer: {producer}

📱 Connect:"""
        
        if socials.get("instagram"):
            desc += f"\n▸ Instagram: https://instagram.com/{socials['instagram'].lstrip('@')}"
        if socials.get("twitter"):
            desc += f"\n▸ Twitter/X: https://x.com/{socials['twitter'].lstrip('@')}"
        if socials.get("youtube"):
            desc += f"\n▸ Subscribe: {socials['youtube']}"
        if socials.get("beatstars"):
            desc += f"\n▸ BeatStars: {socials['beatstars']}"
        
        if chapters:
            desc += f"\n\n📍 Chapters:\n{chapters}"
        
        desc += f"""

⚠️ Usage:
▸ Credit "{producer}" in your title
▸ For exclusive rights, DM or email

🏷️ Tags:
{tags}

#TypeBeat #{year} #{genre.replace(' ', '')} #Instrumental #Beats #{producer.replace(' ', '')}"""
        
        return desc
    
    def generate_chapter_markers(self, structure):
        """Convert beat structure to YouTube chapter format."""
        if not structure:
            return ""
        
        chapters = []
        for section in structure:
            start = section.get("start", 0)
            label = section.get("label", "Section")
            
            minutes = int(start // 60)
            seconds = int(start % 60)
            timestamp = f"{minutes}:{seconds:02d}"
            chapters.append(f"{timestamp} {label}")
        
        return "\n".join(chapters)
    
    def export_metadata_json(self, output_path, metadata):
        """Export full metadata as JSON (for archival/backup)."""
        metadata["exported_at"] = datetime.now().isoformat()
        metadata["producer"] = self.settings.get("producer_name", "")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        return output_path
