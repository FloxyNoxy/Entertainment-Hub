from flask import Flask, render_template, jsonify
import requests
import os
from datetime import datetime
import threading
import time

app = Flask(__name__)

# Configuration
TMDB_API_KEY = os.getenv('TMDB_API_KEY', 'your_tmdb_api_key_here')
TMDB_BASE_URL = 'https://api.themoviedb.org/3'
KITSU_API_URL = 'https://kitsu.io/api/edge'

class DataFetcher:
    def __init__(self):
        self.cached_data = {
            'movies': {
                'top_rated': [],
                'now_playing': []
            },
            'tv_shows': {
                'top_rated': [],
                'airing_today': []
            },
            'anime': {
                'top_rated': [],
                'current_season': []
            }
        }
        self.last_updated = None
        
    def fetch_tmdb_data(self, endpoint, params=None):
        """Fetch data from TMDB API"""
        try:
            url = f"{TMDB_BASE_URL}/{endpoint}"
            default_params = {
                'api_key': TMDB_API_KEY,
                'language': 'en-US',
                'page': 1
            }
            if params:
                default_params.update(params)
                
            response = requests.get(url, params=default_params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching TMDB data from {endpoint}: {e}")
            return None
    
    def fetch_kitsu_data(self, endpoint, params=None):
        """Fetch data from Kitsu API"""
        try:
            url = f"{KITSU_API_URL}/{endpoint}"
            headers = {
                'Accept': 'application/vnd.api+json',
                'Content-Type': 'application/vnd.api+json'
            }
            response = requests.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching Kitsu data from {endpoint}: {e}")
            return None
    
    def fetch_tmdb_genres(self, media_type='movie'):
        """Fetch genre mapping from TMDB"""
        try:
            data = self.fetch_tmdb_data(f'genre/{media_type}/list')
            if data and 'genres' in data:
                return {genre['id']: genre['name'] for genre in data['genres']}
            return {}
        except Exception as e:
            print(f"Error fetching {media_type} genres: {e}")
            return {}
    
    def fetch_kitsu_genres(self, anime_id):
        """Fetch genres for a specific anime from Kitsu"""
        try:
            data = self.fetch_kitsu_data(f'anime/{anime_id}/genres')
            if data and 'data' in data:
                genres = []
                for genre_data in data['data']:
                    genre_name = genre_data.get('attributes', {}).get('name')
                    if genre_name:
                        genres.append(genre_name)
                return genres[:3]  # Return first 3 genres
            return []
        except Exception as e:
            print(f"Error fetching genres for anime {anime_id}: {e}")
            return []
    
    def fetch_top_rated_movies(self):
        """Fetch top rated movies from TMDB"""
        try:
            data = self.fetch_tmdb_data('movie/top_rated')
            genre_map = self.fetch_tmdb_genres('movie')
            
            if not data or 'results' not in data:
                return []
            
            movies = []
            for movie in data['results'][:10]:
                # Get genre names
                genre_ids = movie.get('genre_ids', [])
                genres = [genre_map.get(genre_id, '') for genre_id in genre_ids[:2] if genre_map.get(genre_id)]
                
                movies.append({
                    'title': movie.get('title', 'N/A'),
                    'rating': round(movie.get('vote_average', 0), 1),
                    'year': movie.get('release_date', '')[:4] if movie.get('release_date') else 'N/A',
                    'poster': f"https://image.tmdb.org/t/p/w200{movie.get('poster_path', '')}" if movie.get('poster_path') else None,
                    'overview': movie.get('overview', 'No description available.'),
                    'genres': genres
                })
            return movies
        except Exception as e:
            print(f"Error in fetch_top_rated_movies: {e}")
            return []
    
    def fetch_now_playing_movies(self):
        """Fetch now playing movies from TMDB"""
        try:
            data = self.fetch_tmdb_data('movie/now_playing')
            genre_map = self.fetch_tmdb_genres('movie')
            
            if not data or 'results' not in data:
                return []
            
            movies = []
            for movie in data['results'][:10]:
                # Get genre names
                genre_ids = movie.get('genre_ids', [])
                genres = [genre_map.get(genre_id, '') for genre_id in genre_ids[:2] if genre_map.get(genre_id)]
                
                movies.append({
                    'title': movie.get('title', 'N/A'),
                    'rating': round(movie.get('vote_average', 0), 1),
                    'year': movie.get('release_date', '')[:4] if movie.get('release_date') else 'N/A',
                    'poster': f"https://image.tmdb.org/t/p/w200{movie.get('poster_path', '')}" if movie.get('poster_path') else None,
                    'overview': movie.get('overview', 'No description available.'),
                    'genres': genres
                })
            return movies
        except Exception as e:
            print(f"Error in fetch_now_playing_movies: {e}")
            return []
    
    def fetch_top_rated_tv_shows(self):
        """Fetch top rated TV shows from TMDB"""
        try:
            data = self.fetch_tmdb_data('tv/top_rated')
            genre_map = self.fetch_tmdb_genres('tv')
            
            if not data or 'results' not in data:
                return []
            
            tv_shows = []
            for show in data['results'][:10]:
                # Get genre names
                genre_ids = show.get('genre_ids', [])
                genres = [genre_map.get(genre_id, '') for genre_id in genre_ids[:2] if genre_map.get(genre_id)]
                
                tv_shows.append({
                    'title': show.get('name', 'N/A'),
                    'rating': round(show.get('vote_average', 0), 1),
                    'year': show.get('first_air_date', '')[:4] if show.get('first_air_date') else 'N/A',
                    'poster': f"https://image.tmdb.org/t/p/w200{show.get('poster_path', '')}" if show.get('poster_path') else None,
                    'overview': show.get('overview', 'No description available.'),
                    'genres': genres
                })
            return tv_shows
        except Exception as e:
            print(f"Error in fetch_top_rated_tv_shows: {e}")
            return []
    
    def fetch_airing_today_tv_shows(self):
        """Fetch TV shows airing today from TMDB"""
        try:
            data = self.fetch_tmdb_data('tv/airing_today')
            genre_map = self.fetch_tmdb_genres('tv')
            
            if not data or 'results' not in data:
                return []
            
            tv_shows = []
            for show in data['results'][:10]:
                # Get genre names
                genre_ids = show.get('genre_ids', [])
                genres = [genre_map.get(genre_id, '') for genre_id in genre_ids[:2] if genre_map.get(genre_id)]
                
                tv_shows.append({
                    'title': show.get('name', 'N/A'),
                    'rating': round(show.get('vote_average', 0), 1),
                    'year': show.get('first_air_date', '')[:4] if show.get('first_air_date') else 'N/A',
                    'poster': f"https://image.tmdb.org/t/p/w200{show.get('poster_path', '')}" if show.get('poster_path') else None,
                    'overview': show.get('overview', 'No description available.'),
                    'genres': genres
                })
            return tv_shows
        except Exception as e:
            print(f"Error in fetch_airing_today_tv_shows: {e}")
            return []
    
    def fetch_kitsu_top_rated_anime(self):
        """Fetch top rated anime from Kitsu API"""
        try:
            print("Fetching top rated anime from Kitsu...")
            data = self.fetch_kitsu_data('anime', {
                'page[limit]': 10,
                'sort': '-average_rating',
                'fields[anime]': 'titles,canonicalTitle,averageRating,posterImage,startDate,synopsis'
            })
            
            print(f"Kitsu top rated response: {data is not None}")
            
            if not data or 'data' not in data:
                print("No data found in Kitsu response")
                return []
            
            anime_list = []
            for anime in data['data']:
                attributes = anime.get('attributes', {})
                title = attributes.get('canonicalTitle', 'N/A')
                anime_id = anime.get('id')
                
                # Get rating and handle None case
                rating = attributes.get('averageRating')
                if rating:
                    rating = round(float(rating) / 10, 1)
                else:
                    rating = 'N/A'
                
                # Get poster image
                poster_image = attributes.get('posterImage', {})
                poster = poster_image.get('medium') or poster_image.get('small')
                
                # Fetch genres for this anime
                genres = self.fetch_kitsu_genres(anime_id) if anime_id else []
                
                anime_list.append({
                    'title': title,
                    'rating': rating,
                    'year': attributes.get('startDate', '')[:4] if attributes.get('startDate') else 'N/A',
                    'poster': poster,
                    'overview': attributes.get('synopsis', 'No description available.')[:150] + '...' if attributes.get('synopsis') else 'No description available.',
                    'genres': genres
                })
            
            print(f"Processed {len(anime_list)} top rated anime")
            return anime_list
            
        except Exception as e:
            print(f"Error in fetch_kitsu_top_rated_anime: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def fetch_kitsu_current_season_anime(self):
        """Fetch current season anime from Kitsu API - increased limit"""
        try:
            print("Fetching current season anime from Kitsu...")
            
            # Get current season and year
            current_year = datetime.now().year
            current_month = datetime.now().month
            
            # Determine current season
            if current_month in [1, 2, 3]:
                season = 'winter'
            elif current_month in [4, 5, 6]:
                season = 'spring'
            elif current_month in [7, 8, 9]:
                season = 'summer'
            else:
                season = 'fall'
            
            print(f"Current season: {season} {current_year}")
            
            # Increased limit to 20 for current season
            data = self.fetch_kitsu_data('anime', {
                'page[limit]': 20,  # Increased from 10 to 20
                'sort': '-user_count',
                'filter[status]': 'current',
                'fields[anime]': 'titles,canonicalTitle,averageRating,posterImage,startDate,synopsis,status'
            })
            
            print(f"Kitsu current season response: {data is not None}")
            
            if not data or 'data' not in data:
                print("No data found in current season Kitsu response")
                # Fallback: get recent popular anime with increased limit
                data = self.fetch_kitsu_data('anime', {
                    'page[limit]': 20,
                    'sort': '-startDate',
                    'fields[anime]': 'titles,canonicalTitle,averageRating,posterImage,startDate,synopsis'
                })
            
            if not data or 'data' not in data:
                return []
            
            anime_list = []
            for anime in data['data']:
                attributes = anime.get('attributes', {})
                title = attributes.get('canonicalTitle', 'N/A')
                anime_id = anime.get('id')
                
                # Get rating and handle None case
                rating = attributes.get('averageRating')
                if rating:
                    rating = round(float(rating) / 10, 1)
                else:
                    rating = 'N/A'
                
                # Get poster image
                poster_image = attributes.get('posterImage', {})
                poster = poster_image.get('medium') or poster_image.get('small')
                
                # Fetch genres for this anime
                genres = self.fetch_kitsu_genres(anime_id) if anime_id else []
                
                anime_list.append({
                    'title': title,
                    'rating': rating,
                    'year': attributes.get('startDate', '')[:4] if attributes.get('startDate') else 'N/A',
                    'poster': poster,
                    'overview': attributes.get('synopsis', 'No description available.')[:150] + '...' if attributes.get('synopsis') else 'No description available.',
                    'genres': genres
                })
            
            print(f"Processed {len(anime_list)} current season anime")
            return anime_list
            
        except Exception as e:
            print(f"Error in fetch_kitsu_current_season_anime: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def update_all_data(self):
        """Update all data sources"""
        print("Updating data...")
        
        # TMDB Movies
        print("Fetching movies...")
        self.cached_data['movies']['top_rated'] = self.fetch_top_rated_movies()
        self.cached_data['movies']['now_playing'] = self.fetch_now_playing_movies()
        
        # TMDB TV Shows
        print("Fetching TV shows...")
        self.cached_data['tv_shows']['top_rated'] = self.fetch_top_rated_tv_shows()
        self.cached_data['tv_shows']['airing_today'] = self.fetch_airing_today_tv_shows()
        
        # Kitsu Anime
        print("Fetching anime...")
        self.cached_data['anime']['top_rated'] = self.fetch_kitsu_top_rated_anime()
        self.cached_data['anime']['current_season'] = self.fetch_kitsu_current_season_anime()
        
        self.last_updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print("Data update complete!")
        print(f"Anime data - Top: {len(self.cached_data['anime']['top_rated'])}, Current: {len(self.cached_data['anime']['current_season'])}")
    
    def get_data(self):
        return self.cached_data, self.last_updated

# Global fetcher instance
fetcher = DataFetcher()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data')
def get_api_data():
    data, last_updated = fetcher.get_data()
    return jsonify({
        'data': data,
        'last_updated': last_updated
    })

@app.route('/api/refresh')
def refresh_data():
    fetcher.update_all_data()
    return jsonify({'status': 'success', 'message': 'Data refreshed!'})

@app.route('/api/debug')
def debug_data():
    """Debug endpoint to check what data is being fetched"""
    data, last_updated = fetcher.get_data()
    debug_info = {
        'last_updated': last_updated,
        'anime_top_count': len(data['anime']['top_rated']),
        'anime_current_count': len(data['anime']['current_season']),
        'anime_top_sample': data['anime']['top_rated'][:2] if data['anime']['top_rated'] else [],
        'anime_current_sample': data['anime']['current_season'][:2] if data['anime']['current_season'] else []
    }
    return jsonify(debug_info)

def background_updater():
    """Background thread to update data periodically"""
    while True:
        fetcher.update_all_data()
        # Update every 60 minutes
        time.sleep(3600)

if __name__ == '__main__':
    # Check if TMDB API key is set
    if TMDB_API_KEY == 'your_tmdb_api_key_here':
        print("WARNING: Please set your TMDB API key!")
        print("Get a free API key from: https://www.themoviedb.org/settings/api")
        print("Then set it as environment variable: TMDB_API_KEY=your_api_key_here")
    
    # Initial data load
    print("Starting initial data load...")
    fetcher.update_all_data()
    
    # Start background updater thread
    updater_thread = threading.Thread(target=background_updater, daemon=True)
    updater_thread.start()
    
    print("Server starting on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)