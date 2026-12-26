# gets events in Berlin and saves them in site/events.json
import requests
import json
import os
from datetime import date, datetime, timedelta

DAYS = 30
KULTUR_API = "https://api-v2.kulturdaten.berlin/api"

# tell the website who is asking
HEADERS = {"User-Agent": "berlin-event-calendar/1.0 (student project)"}

# their categories -> my types
KULTUR_TYPES = {
    "Art": "art",
    "Exhibitions": "art",
    "Music": "music",
    "Dance": "dance",
    "Stages": "theater",
    "Children": "kids",
    "Education": "course",
    "Health": "health",
    "Politics": "politics",
    "Conferences": "talk", "Lectures": "talk", "InformationEvents": "talk",
    "Recreation": "social", "Seniors": "social", "Women": "social",
    "WeeklyMarkets": "market",
    "ChristmasTime": "christmas"
}


# the events only have ids, the titles and addresses are in other lists
def search_kultur(kind, rows):
    ids = []
    for row in rows:
        if row[kind] and row[kind][0]["referenceId"] not in ids:
            ids.append(row[kind][0]["referenceId"])

    result = {}
    # not more than 400 at once
    for i in range(0, len(ids), 400):
        body = {"searchFilter": {"identifier": {"$in": ids[i:i + 400]}}}
        r = requests.post(KULTUR_API + "/" + kind + "/search?page=1&pageSize=500", json=body, headers=HEADERS, timeout=60)
        for item in r.json()["data"][kind]:
            result[item["identifier"]] = item
    return result


def get_kultur(start, end):
    rows = []
    page = 1
    while True:
        url = KULTUR_API + "/events?pageSize=500&page=" + str(page) + "&startDate=" + start + "&endDate=" + end
        new_rows = requests.get(url, headers=HEADERS, timeout=60).json()["data"]["events"]
        rows += new_rows
        # the last page is not full
        if len(new_rows) < 500:
            break
        page += 1

    attractions = search_kultur("attractions", rows)
    locations = search_kultur("locations", rows)

    events = []
    for row in rows:
        if not row["attractions"] or not row["locations"]:
            continue
        info = attractions.get(row["attractions"][0]["referenceId"])
        place = locations.get(row["locations"][0]["referenceId"])
        if info == None or place == None:
            continue

        when = row["schedule"]
        types = []
        for tag in info["tags"]:
            # attraction.category.Music -> Music
            tag = tag.split(".")[-1]
            if tag in KULTUR_TYPES and KULTUR_TYPES[tag] not in types:
                types.append(KULTUR_TYPES[tag])

        price = None
        if "admission" in row and row["admission"].get("ticketType") == "ticketType.freeOfCharge":
            price = 0

        address = place.get("address", {})
        events.append({
            "title": info["title"].get("de", ""),
            "text": info["description"].get("de", ""),
            "date": when["startDate"],
            "end_date": when.get("endDate") or when["startDate"],
            "time": when["startTime"][:5],
            "end_time": when.get("endTime", "")[:5],
            "types": types,
            "place": place["title"].get("de", "") + ", " + address.get("streetAddress", ""),
            "zip": address.get("postalCode", ""),
            "price": price,
            "url": info.get("website", ""),
            "source": "kulturdaten.berlin"
        })
    return events


def sort_key(event):
    return event["date"] + event["time"]


def main():
    today = date.today()
    start = str(today)
    end = str(today + timedelta(days=DAYS))

    events = get_kultur(start, end)
    print("kulturdaten", len(events))
    events.sort(key=sort_key)

    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    os.makedirs("site", exist_ok=True)
    with open("site/events.json", "w", encoding="utf-8") as file:
        json.dump({"updated": updated, "events": events}, file, ensure_ascii=False)


if __name__ == "__main__":
    main()
