from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import re
import csv

ICS_FILE = "inkNfiber.ics"
CSV_FILE = "inkNfiber_hours.csv"


def parse_ics_datetime(dt_str, tz):
    """Parse datetime strings safely for all common ICS formats."""
    if dt_str.endswith("Z"):
        dt_str = dt_str[:-1]
        is_utc = True
    else:
        is_utc = False

    fmt_candidates = [
        "%Y%m%dT%H%M%S",
        "%Y%m%dT%H%M",
        "%Y%m%d"
    ]

    dt = None
    for fmt in fmt_candidates:
        try:
            dt = datetime.strptime(dt_str, fmt)
            break
        except ValueError:
            continue

    if dt is None:
        raise ValueError(f"❌ Unrecognized datetime format: {dt_str}")

    if is_utc:
        dt = dt.replace(tzinfo=timezone.utc)
        if tz:
            dt = dt.astimezone(tz)
    elif tz:
        dt = dt.replace(tzinfo=tz)

    return dt


def extract_events(ics_path):
    with open(ics_path, "r") as f:
        lines = f.read().splitlines()

    events = []
    in_event = False
    current = {}

    for line in lines:
        line = line.strip()
        if line == "BEGIN:VEVENT":
            in_event = True
            current = {}
            continue
        if line == "END:VEVENT":
            if "DTSTART" in current and "DTEND" in current:
                events.append(current)
            in_event = False
            continue
        if not in_event:
            continue

        m = re.match(r"^([A-Z-]+)(;[^:]+)?:([\s\S]*)$", line)
        if not m:
            continue
        prop, params, value = m.groups()
        tz = None
        if params and "TZID=" in params:
            tzid = re.search(r"TZID=([^;:]+)", params)
            if tzid:
                tz = ZoneInfo(tzid.group(1))

        if prop in ("DTSTART", "DTEND"):
            current[prop] = parse_ics_datetime(value, tz)
        elif prop == "SUMMARY":
            current["SUMMARY"] = value.strip()

    return events


def write_csv(events, csv_path):
    total_hours = 0
    daily_hours = {}

    with open(csv_path, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Summary", "Date", "Start", "End", "Duration (hours)"])

        for ev in events:
            start, end = ev["DTSTART"], ev["DTEND"]
            duration = round((end - start).total_seconds() / 3600, 2)
            total_hours += duration
            day = start.date()

            # accumulate total hours per day
            daily_hours[day] = daily_hours.get(day, 0) + duration

            writer.writerow([
                ev.get("SUMMARY", ""),
                day,
                start.strftime("%Y-%m-%d %H:%M"),
                end.strftime("%Y-%m-%d %H:%M"),
                duration,
            ])

        # calculate average per day
        average_per_day = total_hours / len(daily_hours) if daily_hours else 0

        writer.writerow([])
        writer.writerow(["TOTAL", "", "", "", round(total_hours, 2)])
        writer.writerow(["AVERAGE PER DAY", "", "", "", round(average_per_day, 2)])


def main():
    events = extract_events(ICS_FILE)
    write_csv(events, CSV_FILE)
    print(f"✅ Exported {len(events)} events → {CSV_FILE}")


if __name__ == "__main__":
    main()
