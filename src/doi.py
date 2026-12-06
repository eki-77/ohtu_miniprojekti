import requests

def get_metadata(doi = "10.1163/15685241-20251582"):
    url = "https://api.crossref.org/works/doi/"
    response = requests.get(url+doi, timeout=10)
    response_json = response.json()["message"]
    data = {}

    data["title"] = response_json.get("title", "")[0]
    if "author" in response_json:
        data["author"] = " and ".join([name["family"]+", "+name["given"] for \
            name in response_json["author"]])
    journals = response_json.get("container-title") or []
    data["journal"] = journals[0] if journals else ""
    data["year"] = response_json.get("published", {}).get("date-parts")[0][0]
    data["volume"] = response_json.get("volume", "")
    data["number"] = response_json.get("issue", "")
    return data
