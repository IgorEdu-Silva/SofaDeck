(() => {
  const PER_ROW = 8;
  const SHELVES = { richShelfRenderer: "contents", shelfRenderer: "content", itemSectionRenderer: "contents" };

  const LANGUAGE = "pt";
  const ASKED = "sofadeck-idioma";

  const wait = (time) => new Promise((resolve) => setTimeout(resolve, time));

  async function ready() {
    for (let attempt = 0; attempt < 60; attempt += 1) {
      if (globalThis.ytInitialData && globalThis.ytcfg?.get?.("INNERTUBE_CONTEXT")) {
        return;
      }
      await wait(200);
    }
    throw new Error("sem resposta");
  }

  async function speakPortuguese() {
    if (ytcfg.get("INNERTUBE_CONTEXT").client.hl.startsWith(LANGUAGE) || sessionStorage.getItem(ASKED)) {
      return;
    }
    sessionStorage.setItem(ASKED, "1");
    const kept = (document.cookie.match(/(?:^|; )PREF=([^;]*)/)?.[1] ?? "").split("&").filter((part) => part && !part.startsWith("hl="));
    document.cookie = `PREF=${[`hl=${LANGUAGE}`, ...kept].join("&")}; domain=.youtube.com; path=/; secure; max-age=31536000`;
    location.reload();
    await new Promise(() => {});
  }

  async function request(endpoint, body) {
    const response = await fetch(`/youtubei/v1/${endpoint}?prettyPrint=false`, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ context: ytcfg.get("INNERTUBE_CONTEXT"), ...body }),
    });
    if (!response.ok) {
      throw new Error(String(response.status));
    }
    return response.json();
  }

  const text = (value) => value?.simpleText ?? value?.content ?? value?.runs?.map((run) => run.text).join("") ?? "";

  function find(node, name) {
    if (!node || typeof node !== "object") {
      return undefined;
    }
    if (name in node) {
      return node[name];
    }
    for (const child of Object.values(node)) {
      const found = find(child, name);
      if (found !== undefined) {
        return found;
      }
    }
    return undefined;
  }

  const picture = (sources) => (sources ?? []).reduce((best, item) => ((item.width ?? 0) >= (best.width ?? 0) ? item : best), {}).url ?? "";

  function fromVideo(video) {
    const id = video.videoId;
    return id && {
      id,
      title: text(video.title),
      detail: [text(video.shortBylineText ?? video.longBylineText), text(video.shortViewCountText), text(video.publishedTimeText)].filter(Boolean).join(" · "),
      picture: picture(video.thumbnail?.thumbnails) || `https://i.ytimg.com/vi/${id}/mqdefault.jpg`,
      length: text(video.lengthText),
      progress: (find(video.thumbnailOverlays, "percentDurationWatched") ?? 0) / 100,
      target: `/watch?v=${id}`,
    };
  }

  function fromLockup(lockup) {
    const target = find(lockup.rendererContext, "webCommandMetadata")?.url ?? "";
    const data = lockup.metadata?.lockupMetadataViewModel;
    if (!target.startsWith("/watch") || !data) {
      return null;
    }
    const parts = (find(data.metadata, "metadataRows") ?? []).flatMap((row) => row.metadataParts ?? []);
    return {
      id: lockup.contentId,
      title: text(data.title),
      detail: parts.map((part) => text(part.text)).filter(Boolean).slice(0, 3).join(" · "),
      picture: picture(find(lockup.contentImage, "sources")),
      length: find(lockup.contentImage, "thumbnailBadgeViewModel")?.text ?? "",
      progress: (find(lockup.contentImage, "startPercent") ?? 0) / 100,
      target,
    };
  }

  const READERS = {
    videoRenderer: fromVideo, gridVideoRenderer: fromVideo, playlistVideoRenderer: fromVideo,
    compactVideoRenderer: fromVideo, lockupViewModel: fromLockup,
  };

  function collect(node, rows, current) {
    if (!node || typeof node !== "object") {
      return;
    }
    for (const [name, value] of Object.entries(node)) {
      if (name in READERS) {
        const item = READERS[name](value);
        if (item) {
          current.items.push(item);
        }
      } else if (name in SHELVES) {
        const title = text(value.title) || text(find(value.header, "title"));
        const shelf = title ? { title, items: [] } : current;
        if (title) {
          rows.push(shelf);
        }
        collect(value[SHELVES[name]], rows, shelf);
      } else if (name !== "reelShelfRenderer" && name !== "topbar") {
        collect(value, rows, current);
      }
    }
  }

  function split(row) {
    const parts = [];
    for (let start = 0; start < row.items.length; start += PER_ROW) {
      parts.push({ title: start ? "" : row.title, items: row.items.slice(start, start + PER_ROW) });
    }
    return parts;
  }

  function answer(data, title = "") {
    const loose = { title, items: [] };
    const rows = [loose];
    collect(data.contents ?? data.onResponseReceivedActions ?? data.onResponseReceivedCommands ?? data, rows, loose);
    const known = new Set();
    for (const row of rows) {
      row.items = row.items.filter((item) => !known.has(item.id) && known.add(item.id));
    }
    return {
      state: "pronto",
      rows: rows.filter((row) => row.items.length).flatMap(split),
      more: find(data, "continuationItemRenderer")?.continuationEndpoint?.continuationCommand?.token ?? "",
    };
  }

  function language(code, fallback) {
    try {
      const name = new Intl.DisplayNames(["pt-BR"], { type: "language" }).of(code);
      return name[0].toUpperCase() + name.slice(1);
    } catch {
      return fallback;
    }
  }

  const player = () => document.getElementById("movie_player");
  const tracks = () => player()?.getPlayerResponse?.()?.captions?.playerCaptionsTracklistRenderer?.captionTracks ?? [];

  function options() {
    if (!player()?.getPlayerResponse?.()) {
      return null;
    }
    const current = player().isSubtitlesOn?.() ? player().getOption("captions", "track")?.vss_id ?? "" : "";
    const subtitles = tracks().map((track) => ({
      id: track.vssId, name: language(track.languageCode, text(track.name)) + (track.kind === "asr" ? " (automática)" : ""), chosen: track.vssId === current,
    }));
    const levels = (player().getAvailableQualityData?.() ?? []).filter((level) => level.isPlayable && level.quality !== "auto");
    const wanted = globalThis.sofadeckQuality ?? player().getPreferredQuality?.() ?? "auto";
    const qualities = levels.length ? [{ id: "auto", name: "Automática" }, ...levels.map((level) => ({ id: level.quality, name: level.qualityLabel }))] : [];
    return {
      subtitles: subtitles.length ? [{ id: "", name: "Desligadas", chosen: !subtitles.some((track) => track.chosen) }, ...subtitles] : [],
      qualities: qualities.map((level) => ({ ...level, chosen: level.id === wanted })),
    };
  }

  async function subtitle(id) {
    const track = tracks().find((item) => item.vssId === id);
    player().loadModule("captions");
    if (track) {
      for (let attempt = 0; attempt < 10 && !player().getOption("captions", "tracklist"); attempt += 1) {
        await wait(200);
      }
      player().setOption("captions", "track", { languageCode: track.languageCode, kind: track.kind ?? "", name: text(track.name), vss_id: id });
    } else {
      player().setOption("captions", "track", {});
    }
  }

  function quality(id) {
    globalThis.sofadeckQuality = id;
    player().setPlaybackQualityRange(id, id);
  }

  function signedIn() {
    if (location.host.endsWith("google.com")) {
      [...document.querySelectorAll('button, a, [role="button"], [role="link"]')]
        .find((item) => /^(continue|continuar|prosseguir|ir)\b.*\byoutube$/i.test(item.innerText.replace(/\s+/g, " ").trim()))?.click();
      return false;
    }
    return location.host === "www.youtube.com" && Boolean(globalThis.ytcfg?.get("LOGGED_IN"));
  }

  return {
    options, subtitle, quality, signedIn,
    read: async (title) => {
      await ready();
      await speakPortuguese();
      return { ...answer(ytInitialData, title), signedIn: Boolean(ytcfg.get("LOGGED_IN")) };
    },
    highlights: async (channels, limit) => {
      const pages = await Promise.all(channels.map((browseId) => request("browse", { browseId }).catch(() => ({}))));
      return { rows: pages.flatMap((page) => answer(page).rows.filter((row) => row.title).slice(0, limit)) };
    },
    more: async (token) => answer(await request("search", { continuation: token })),
  };
})()
