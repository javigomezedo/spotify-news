from spotify_news.spotify.client import SpotifyClient

client = SpotifyClient()
result = client.get_album("235")
print(result)
