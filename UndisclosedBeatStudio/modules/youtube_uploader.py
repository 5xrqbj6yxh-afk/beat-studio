"""
YouTube Uploader - Handles OAuth2 authentication and video upload to YouTube.
"""

import os
import json
import pickle
from pathlib import Path


class YouTubeUploader:
    """Handles YouTube authentication and video upload."""
    
    def __init__(self, app_data_dir: str):
        self.app_data_dir = app_data_dir
        self.credentials_file = os.path.join(app_data_dir, "youtube_credentials.pickle")
        self.client_secrets_file = os.path.join(app_data_dir, "client_secrets.json")
        self.credentials = None
        self._service = None
    
    def is_authenticated(self):
        """Check if YouTube credentials exist and are valid."""
        if os.path.exists(self.credentials_file):
            try:
                with open(self.credentials_file, 'rb') as f:
                    self.credentials = pickle.load(f)
                return self.credentials and self.credentials.valid
            except Exception:
                pass
        return False
    
    def has_client_secrets(self):
        """Check if client_secrets.json is configured."""
        return os.path.exists(self.client_secrets_file)
    
    def authenticate(self):
        """Run OAuth2 flow to authenticate with YouTube."""
        if not self.has_client_secrets():
            raise FileNotFoundError(
                "client_secrets.json not found.\n\n"
                "To enable YouTube upload:\n"
                "1. Go to console.cloud.google.com\n"
                "2. Create a project and enable YouTube Data API v3\n"
                "3. Create OAuth 2.0 credentials (Desktop App)\n"
                "4. Download client_secrets.json\n"
                f"5. Place it in: {self.app_data_dir}"
            )
        
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            
            SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
            
            # Check for existing credentials
            if os.path.exists(self.credentials_file):
                with open(self.credentials_file, 'rb') as f:
                    self.credentials = pickle.load(f)
            
            if not self.credentials or not self.credentials.valid:
                if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                    self.credentials.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.client_secrets_file, SCOPES)
                    self.credentials = flow.run_local_server(port=0)
                
                # Save credentials
                with open(self.credentials_file, 'wb') as f:
                    pickle.dump(self.credentials, f)
            
            return True
            
        except Exception as e:
            raise RuntimeError(f"Authentication failed: {e}")
    
    def get_service(self):
        """Get authenticated YouTube service."""
        if not self.credentials:
            raise RuntimeError("Not authenticated. Call authenticate() first.")
        
        if not self._service:
            from googleapiclient.discovery import build
            self._service = build('youtube', 'v3', credentials=self.credentials)
        
        return self._service
    
    def upload_video(self, video_path, title, description, tags=None, 
                     category_id="10", privacy="private", 
                     progress_callback=None):
        """Upload a video to YouTube.
        
        Args:
            video_path: Path to the MP4 file
            title: Video title
            description: Video description
            tags: List of tags
            category_id: YouTube category (10 = Music)
            privacy: "private", "unlisted", or "public"
            progress_callback: Function(progress, status) for updates
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        service = self.get_service()
        
        if tags is None:
            tags = []
        elif isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",")]
        
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': tags[:500],  # YouTube limit
                'categoryId': category_id,
            },
            'status': {
                'privacyStatus': privacy,
                'selfDeclaredMadeForKids': False,
            }
        }
        
        try:
            from googleapiclient.http import MediaFileUpload
            
            media = MediaFileUpload(
                video_path,
                mimetype='video/mp4',
                resumable=True,
                chunksize=1024*1024*5  # 5MB chunks
            )
            
            request = service.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status and progress_callback:
                    progress_callback(status.progress(), f"Uploading: {int(status.progress()*100)}%")
            
            video_id = response.get('id', '')
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            if progress_callback:
                progress_callback(1.0, f"Upload complete! {video_url}")
            
            return {
                "success": True,
                "video_id": video_id,
                "url": video_url
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def set_thumbnail(self, video_id, thumbnail_path):
        """Set a custom thumbnail for an uploaded video."""
        if not os.path.exists(thumbnail_path):
            return False
        
        try:
            service = self.get_service()
            from googleapiclient.http import MediaFileUpload
            
            media = MediaFileUpload(thumbnail_path, mimetype='image/jpeg')
            service.thumbnails().set(
                videoId=video_id,
                media_body=media
            ).execute()
            return True
        except Exception:
            return False
