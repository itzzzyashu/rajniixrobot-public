import json
from typing import Any, Dict, List, Optional
import urllib.request as url

VERSION = "1.1.0"
APIURL = "https://api.github.com/repos/"


def vercheck() -> str:
    return str(VERSION)


# Repo-wise stuff
def getData(repoURL: str) -> Optional[List[Dict[str, Any]]]:
    endpoint = f"{APIURL}{repoURL.strip('/')}/releases"
    req = url.Request(
        endpoint,
        headers={
            "User-Agent": f"RajniiRobot/{VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with url.urlopen(req, timeout=15) as data_raw:
            parsed = json.loads(data_raw.read().decode("utf-8"))
            return parsed if isinstance(parsed, list) else None
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def getReleaseData(
    repoData: Optional[List[Dict[str, Any]]], index: int
) -> Optional[Dict[str, Any]]:
    if not repoData or not isinstance(repoData, list):
        return None
    if 0 <= index < len(repoData):
        return repoData[index]
    return None


# Release-wise stuff
def getAuthor(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:
    if not releaseData:
        return None
    author = releaseData.get("author")
    return author.get("login") if isinstance(author, dict) else None


def getAuthorUrl(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:
    if not releaseData:
        return None
    author = releaseData.get("author")
    return author.get("html_url") if isinstance(author, dict) else None


def getReleaseName(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:
    return releaseData.get("name") if releaseData else None


def getReleaseTag(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:
    return releaseData.get("tag_name") if releaseData else None


def getReleaseDate(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:
    return releaseData.get("published_at") if releaseData else None


def getAssetsSize(releaseData: Optional[Dict[str, Any]]) -> Optional[int]:
    if not releaseData:
        return None
    assets = releaseData.get("assets")
    return len(assets) if isinstance(assets, list) else 0


def getAssets(releaseData: Optional[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    if not releaseData:
        return None
    assets = releaseData.get("assets")
    return assets if isinstance(assets, list) else None


def getBody(releaseData: Optional[Dict[str, Any]]) -> Optional[str]:  # changelog stuff
    return releaseData.get("body") if releaseData else None


# Asset-wise stuff
def getReleaseFileName(asset: Optional[Dict[str, Any]]) -> Optional[str]:
    return asset.get("name") if asset else None


def getReleaseFileURL(asset: Optional[Dict[str, Any]]) -> Optional[str]:
    return asset.get("browser_download_url") if asset else None


def getDownloadCount(asset: Optional[Dict[str, Any]]) -> Optional[int]:
    return asset.get("download_count") if asset else None


def getSize(asset: Optional[Dict[str, Any]]) -> Optional[int]:
    return asset.get("size") if asset else None