(() => {
  const main = () => [...document.querySelectorAll("video")].sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];

  const COMMANDS = {
    status: () => {
      const video = main();
      return video && { time: video.currentTime, duration: Number.isFinite(video.duration) ? video.duration : 0, paused: video.paused, ready: video.readyState, protected: Boolean(video.mediaKeys) };
    },
    toggle: () => {
      const video = main();
      if (video.paused) video.play().catch(() => {});
      else video.pause();
      return true;
    },
    seek: seconds => {
      const video = main();
      if (location.host === "www.netflix.com") postMessage({ sofadeck: "saltar", seconds }, location.origin);
      else video.currentTime = Math.max(0, Math.min(video.duration || Infinity, video.currentTime + seconds));
      return true;
    }
  };

  chrome.runtime.onMessage.addListener((message, _sender, reply) => {
    if (message.target !== "video" || !main()) return;
    reply(COMMANDS[message.name](message.value));
  });
})();
