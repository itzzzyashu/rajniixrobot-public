def get_readable_time(seconds: int) -> str:
    seconds = max(0, int(seconds))
    if seconds == 0:
        return "0s"

    time_suffix_list = ["s", "m", "h", "days"]
    time_list = []

    for index, suffix in enumerate(time_suffix_list):
        if seconds == 0:
            break
        if index < 2:
            seconds, current = divmod(seconds, 60)
        elif index == 2:
            seconds, current = divmod(seconds, 24)
        else:
            current = seconds
            seconds = 0
        time_list.append(f"{current}{suffix}")

    if len(time_list) == 4:
        days_part = time_list.pop()
        time_list.reverse()
        return f"{days_part}, " + ":".join(time_list)

    time_list.reverse()
    return ":".join(time_list)