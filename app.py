from flask import Flask, render_template, request, jsonify
import requests
from sentence_transformers import SentenceTransformer, util

app = Flask(__name__)
model = SentenceTransformer("all-MiniLM-L6-v2")

# API keys for Serper.dev and YouTube Data API
SERPER_API_KEY = "47afb582a868965dcd3e72ef1a947eeb6130e215"
YOUTUBE_API_KEY = "AIzaSyCaiefwND6RTyFFYueKBCW9qJtDjIeqc9E"

@app.route("/")
def home():
    return render_template("index.html")

def search_web(query):
    """Fetch top-ranked results from Serper.dev"""
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}
    payload = {"q": query, "num": 6}

    try:
        response = requests.post(url, headers=headers, json=payload)
        data = response.json()
        results = []
        for item in data.get("organic", []):
            results.append({
                "title": item.get("title"),
                "snippet": item.get("snippet"),
                "link": item.get("link")
            })
        return results
    except Exception as e:
        print("Search Error:", e)
        return []

def summarize_results(results, query):
    """Rank results using semantic similarity"""
    if not results:
        return None

    query_emb = model.encode(query, convert_to_tensor=True)
    ranked = []

    for r in results:
        combined_text = (r["title"] or "") + " " + (r["snippet"] or "")
        score = util.cos_sim(query_emb, model.encode(combined_text, convert_to_tensor=True)).item()
        ranked.append((score, r))

    ranked.sort(reverse=True, key=lambda x: x[0])
    top_results = ranked[:3]

    summary = "📚 <b>Here's what I found:</b><br><br>"
    for score, r in top_results:
        summary += f"🔹 <b>{r['title']}</b><br>{r['snippet']}<br><a href='{r['link']}' target='_blank'>🔗 Visit Source</a><br><br>"

    return summary

def get_youtube_videos(query):
    """Fetch relevant educational videos"""
    url = f"https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&q={query}&key={YOUTUBE_API_KEY}&maxResults=3"
    try:
        res = requests.get(url).json()
        videos = []
        for item in res.get("items", []):
            title = item["snippet"]["title"]
            video_id = item["id"]["videoId"]
            link = f"https://www.youtube.com/watch?v={video_id}"
            videos.append(f"🎥 <a href='{link}' target='_blank'>{title}</a>")
        return videos
    except Exception as e:
        print("YouTube Error:", e)
        return []

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_input = data.get("message", "")

    if not user_input:
        return jsonify({"response": "Please type a question."})

    results = search_web(user_input)
    summary = summarize_results(results, user_input)
    videos = get_youtube_videos(user_input)

    if not summary:
        summary = "I couldn’t find exact info, but you can try rephrasing your question."

    response = summary + "<br><br>🎓 <b>YouTube recommendations:</b><br>" + "<br>".join(videos)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)
