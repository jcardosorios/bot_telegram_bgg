import requests
import re

GAMES = [
    {"id": "374982", "name": "Nebula", "slug": "nebula"},
    {"id": "411402", "name": "Whispering Woods", "slug": "whispering-woods"}
]

def get_game_rank(game_id, game_slug):
    print(f"Fetching rank for {game_slug} (ID: {game_id}) via HTML")
    url = f"https://boardgamegeek.com/boardgame/{game_id}/{game_slug}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://boardgamegeek.com/'
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        content = response.text
        
        match = re.search(r'"prettyname":"Board Game Rank".*?"rank":\s*"?(\d+)"?', content)
        if match:
            return match.group(1)
            
        return "Rank not found in HTML."
        
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    for game in GAMES:
        rank = get_game_rank(game["id"], game["slug"])
        print(f"{game['name']} Rank: {rank}")
