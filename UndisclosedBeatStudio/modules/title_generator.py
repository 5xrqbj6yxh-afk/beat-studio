"""
Title Generator - Generates optimized Type Beat titles for YouTube SEO.
"""

import random
from datetime import datetime


# Trending artist references by genre (2026)
ARTIST_REFERENCES = {
    "Trap": ["Travis Scott", "Future", "Metro Boomin", "21 Savage", "Gunna", "Young Thug", 
             "Lil Baby", "Playboi Carti", "Don Toliver", "Yeat"],
    "Dark Trap": ["Travis Scott", "21 Savage", "Denzel Curry", "Night Lovell", 
                  "Scarlxrd", "Ghostemane", "Bones", "Xavier Wulf"],
    "Melodic Trap": ["Lil Uzi Vert", "Juice WRLD", "Lil Tecca", "Iann Dior",
                     "The Kid LAROI", "Polo G", "Rod Wave", "Lil Tjay"],
    "Drill": ["Pop Smoke", "Fivio Foreign", "Central Cee", "Headie One",
              "Kay Flock", "Digga D", "Russ Millions", "Tion Wayne"],
    "Rage": ["Playboi Carti", "Ken Carson", "Destroy Lonely", "Yeat",
             "Lancey Foux", "Trippie Redd"],
    "Pluggnb": ["Summrs", "Autumn!", "Kankan", "SoFaygo", "BabySantana"],
    "Hyperpop": ["Bladee", "Ecco2k", "Yung Lean", "Charli XCX", "100 gecs"],
    "R&B": ["The Weeknd", "SZA", "Bryson Tiller", "6LACK", "Summer Walker",
            "Daniel Caesar", "Brent Faiyaz", "Giveon"],
    "Boom Bap": ["J. Cole", "Kendrick Lamar", "Joey Bada$$", "JID",
                 "Nas", "Jay-Z", "Griselda"],
    "Lo-fi": ["Mac Miller", "Isaiah Rashad", "Earl Sweatshirt", "Tyler The Creator"],
}

# Mood descriptors
MOOD_DESCRIPTORS = {
    "Dark": ["Dark", "Sinister", "Menacing", "Eerie", "Haunting", "Ominous"],
    "Aggressive": ["Hard", "Aggressive", "Intense", "Heavy", "Raw", "Brutal"],
    "Melodic": ["Melodic", "Smooth", "Catchy", "Vibey", "Wavy", "Lush"],
    "Chill": ["Chill", "Relaxed", "Laid Back", "Mellow", "Calm", "Peaceful"],
    "Emotional": ["Emotional", "Sad", "Deep", "Heartfelt", "Pain", "Soulful"],
    "Hard": ["Hard", "Banging", "Slapping", "Hitting", "Punching", "Knocking"],
    "Bouncy": ["Bouncy", "Upbeat", "Energetic", "Groovy", "Funky", "Playful"],
    "Ethereal": ["Ethereal", "Spacey", "Dreamy", "Atmospheric", "Floating", "Celestial"],
    "Ambient": ["Ambient", "Atmospheric", "Cinematic", "Immersive", "Textured"],
}

# SEO keywords that perform well
SEO_KEYWORDS = [
    "Type Beat", "Instrumental", "Free", "2026", "NEW",
    "Beat", "Prod", "Hard", "Fire",
]

# Title templates
TITLE_TEMPLATES = [
    '[Artist] Type Beat 2026 - "{Title}" | {Mood} {Genre} Instrumental',
    '[FREE] {Mood} {Genre} Type Beat - "{Title}" | [Artist] Type Beat 2026',
    '"{Title}" - {Mood} [Artist] Type Beat 2026 | {Genre} Instrumental',
    '[Artist] x {Artist2} Type Beat 2026 - "{Title}" | {Mood} {Genre}',
    '[FREE] "{Title}" | {Mood} {Genre} Type Beat 2026 ({Artist} Type Beat)',
    '{Mood} {Genre} Type Beat 2026 - "{Title}" [Artist] Instrumental',
]


class TitleGenerator:
    """Generates optimized YouTube titles for type beats."""
    
    def __init__(self):
        self.year = datetime.now().year
    
    def generate(self, beat_title="", genre="Trap", mood="Dark", artist_ref="", count=5):
        """Generate multiple title suggestions."""
        titles = []
        
        # Get artist references
        if artist_ref:
            artists = [artist_ref]
        else:
            artists = ARTIST_REFERENCES.get(genre, ARTIST_REFERENCES["Trap"])
        
        # Get mood descriptors
        moods = MOOD_DESCRIPTORS.get(mood, [mood])
        
        title = beat_title if beat_title else self._generate_beat_name(mood)
        
        for i in range(count):
            template = random.choice(TITLE_TEMPLATES)
            artist = random.choice(artists) if artists else "Unknown"
            artist2 = random.choice([a for a in artists if a != artist]) if len(artists) > 1 else artist
            mood_word = random.choice(moods)
            
            generated = template.replace("[Artist]", artist)
            generated = generated.replace("{Artist2}", artist2)
            generated = generated.replace("{Title}", title)
            generated = generated.replace("{Mood}", mood_word)
            generated = generated.replace("{Genre}", genre)
            generated = generated.replace("2026", str(self.year))
            
            titles.append(generated)
        
        return titles
    
    def _generate_beat_name(self, mood):
        """Generate a random beat name based on mood."""
        dark_names = ["Shadows", "Midnight", "Void", "Eclipse", "Phantom", "Abyss", "Venom"]
        melodic_names = ["Paradise", "Waves", "Sunset", "Aurora", "Bliss", "Serenity", "Crystal"]
        aggressive_names = ["Warzone", "Rampage", "Fury", "Chaos", "Savage", "Mayhem", "Havoc"]
        chill_names = ["Breeze", "Clouds", "Drift", "Float", "Haze", "Mist", "Rain"]
        
        name_map = {
            "Dark": dark_names,
            "Aggressive": aggressive_names,
            "Melodic": melodic_names,
            "Chill": chill_names,
            "Emotional": melodic_names,
            "Hard": aggressive_names,
            "Bouncy": chill_names,
            "Ethereal": melodic_names,
            "Ambient": chill_names,
        }
        
        names = name_map.get(mood, dark_names)
        return random.choice(names)
    
    def generate_description(self, beat_title, bpm, key, genre, mood, 
                           producer_name="", socials=None, tags=""):
        """Generate a full YouTube description."""
        if socials is None:
            socials = {}
        
        year = self.year
        
        description = f"""🎵 {beat_title} | {genre} Type Beat {year}

Produced by {producer_name}

🔥 Purchase / Lease this beat:
▸ BeatStars: [Your BeatStars Link]
▸ Email: [Your Email]

📊 Beat Information:
▸ BPM: {bpm}
▸ Key: {key}
▸ Genre: {genre}
▸ Mood: {mood}
▸ Produced by: {producer_name}

📱 Follow {producer_name}:"""
        
        if socials.get("instagram"):
            description += f"\n▸ Instagram: https://instagram.com/{socials['instagram'].lstrip('@')}"
        if socials.get("twitter"):
            description += f"\n▸ Twitter/X: https://x.com/{socials['twitter'].lstrip('@')}"
        if socials.get("youtube"):
            description += f"\n▸ YouTube: {socials['youtube']}"
        if socials.get("beatstars"):
            description += f"\n▸ BeatStars: {socials['beatstars']}"
        
        description += f"""

⚠️ IMPORTANT:
▸ If you use this beat, credit "{producer_name}" in your title
▸ For exclusive rights, contact via email or BeatStars

🏷️ Tags:
{tags}

#TypeBeat #{year} #{genre.replace(' ', '')} #Instrumental #FreeBeat #{producer_name.replace(' ', '')} #{mood}TypeBeat"""
        
        return description
    
    def generate_tags(self, genre="Trap", mood="Dark", artist_ref="", beat_title=""):
        """Generate optimized tags for YouTube."""
        year = self.year
        
        base_tags = [
            f"{genre.lower()} type beat {year}",
            f"{mood.lower()} {genre.lower()} beat",
            f"{genre.lower()} instrumental {year}",
            f"type beat {year}",
            f"free {genre.lower()} beat",
            f"{mood.lower()} type beat",
            f"{genre.lower()} beat {year}",
            "type beat",
            "instrumental",
            "free beat",
            f"new {genre.lower()} beats",
        ]
        
        if artist_ref:
            base_tags.insert(0, f"{artist_ref.lower()} type beat")
            base_tags.insert(1, f"{artist_ref.lower()} type beat {year}")
            base_tags.insert(2, f"{artist_ref.lower()} instrumental")
        
        if beat_title:
            base_tags.append(beat_title.lower())
        
        return ", ".join(base_tags)
