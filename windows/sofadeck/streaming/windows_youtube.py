import re

from .youtube import YouTube

CUSTOM = re.compile(r"_custom_\d+(?=\.)")


def plain_picture(item):
    return {**item, "picture": CUSTOM.sub("", item["picture"].partition("?")[0])}


class WindowsYouTube(YouTube):
    @staticmethod
    def _result(data, more=""):
        if data:
            data = {**data, "rows": [{**row, "items": [plain_picture(item) for item in row["items"]]} for row in data["rows"]]}
        return YouTube._result(data, more)
