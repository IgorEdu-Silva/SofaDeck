addEventListener("message", event => {
  if (event.source !== window || event.data?.sofadeck !== "saltar") return;
  const players = window.netflix?.appContext?.state?.playerApp?.getAPI?.()?.videoPlayer;
  const session = players?.getAllPlayerSessionIds?.().find(id => id.includes("watch"));
  const player = session && players.getVideoPlayerBySessionId(session);
  if (player) player.seek(Math.max(0, player.getCurrentTime() + event.data.seconds * 1000));
});
