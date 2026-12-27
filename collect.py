# gets events in Berlin and saves them in site/events.json
import requests
import json
import os
import re
import html
import pandas as pd
from datetime import date, datetime, timedelta

DAYS = 30
KULTUR_API = "https://api-v2.kulturdaten.berlin/api"
TICKETS_URL = "https://www.berlin.de/tickets/"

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

# pages on berlin.de/tickets
TICKET_TYPES = {
    "party": "party",
    "silvester": "party",
    "electronic-dance": "party",
    "pop-rock": "music", "hiphop": "music", "jazz": "music",
    "klassische-konzerte": "music",
    "oper": "music",
    "konzert-highlights": "music", "schlager-volksmusik": "music",
    "musical": "theater",
    "theater": "theater",
    "show": "theater",
    "tanz": "dance",
    "comedy": "comedy", "kabarett": "comedy",
    "sport": "sport",
    "kinder": "kids",
    "literatur": "books",
    "bildung-vortraege": "talk"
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


def get_tickets(start, end):
    events = {}
    for name in TICKET_TYPES:
        r = requests.get(TICKETS_URL + name + "/", headers=HEADERS, timeout=40)
        r.encoding = "utf-8"

        # every event has a json block for google in the page, easier than reading the html
        blocks = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', r.text, re.S)
        for block in blocks:
            e = json.loads(block)
            # some old shows only have a year as the date
            if "location" not in e or len(e.get("startDate", "")) < 16:
                continue
            # the same event can be on more than one page
            if e["url"] in events:
                types = events[e["url"]]["types"]
                if TICKET_TYPES[name] not in types:
                    types.append(TICKET_TYPES[name])
                continue

            # times on the page are utc
            when = pd.to_datetime(e["startDate"]).tz_convert("Europe/Berlin")
            day = str(when.date())
            if day < start or day > end:
                continue

            # cheapest ticket
            price = None
            for offer in e.get("offers", []):
                if offer.get("price") and (price == None or float(offer["price"]) < price):
                    price = float(offer["price"])

            place = e["location"]
            address = place.get("address", {})
            event = {
                "title": html.unescape(e["name"]),
                "text": html.unescape(e.get("description", "")),
                "date": day,
                "end_date": day,
                "time": when.strftime("%H:%M"),
                "end_time": "",
                "types": [TICKET_TYPES[name]],
                "place": html.unescape(place.get("name", "")) + ", " + address.get("streetAddress", ""),
                "zip": address.get("postalCode", ""),
                "price": price,
                "url": e["url"],
                "source": "berlin.de/tickets"
            }
            events[e["url"]] = event
    return list(events.values())


def sort_key(event):
    return event["date"] + event["time"]


def main():
    today = date.today()
    start = str(today)
    end = str(today + timedelta(days=DAYS))

    events = get_kultur(start, end)
    print("kulturdaten", len(events))
    events += get_tickets(start, end)
    print("+ tickets", len(events))
    events.sort(key=sort_key)

    updated = datetime.now().strftime("%Y-%m-%d %H:%M")
    os.makedirs("site", exist_ok=True)
    with open("site/events.json", "w", encoding="utf-8") as file:
        json.dump({"updated": updated, "events": events}, file, ensure_ascii=False)


if __name__ == "__main__":
    main()
