import { useState, useEffect } from "react";

export default function useFleet() {
  const [data, setData] = useState(null);
  const [live, setLive] = useState(false);

  useEffect(() => {
    let stopped = false;
    let current;
    let retry;
    let watchdog;
    let delay = 1000;

    function open() {
      if (stopped) return;
      const stream = new EventSource("/api/stream");
      current = stream;

      function reconnect() {
        if (stopped || current !== stream) return;
        clearTimeout(watchdog);
        current = null;
        // Own the retry loop even when the proxy returns a terminal HTTP error.
        stream.close();
        setLive(false);
        retry = setTimeout(open, delay);
        delay = Math.min(5000, delay * 2);
      }

      function expectSnapshot() {
        clearTimeout(watchdog);
        watchdog = setTimeout(reconnect, 10000);
      }

      stream.onerror = reconnect;
      stream.onmessage = (event) => {
        if (stopped || current !== stream) return;
        try {
          setData(JSON.parse(event.data));
        } catch {
          reconnect();
          return;
        }
        delay = 1000;
        expectSnapshot();
        setLive(true);
      };
      expectSnapshot();
    }

    open();
    return () => {
      stopped = true;
      clearTimeout(retry);
      clearTimeout(watchdog);
      current?.close();
    };
  }, []);

  return { data, live };
}
