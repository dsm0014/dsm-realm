export function activeHandoffs(events, now, windowMs) {
    if (!Array.isArray(events)) {
        return [];
    }

    const seen = new Set();
    const result = [];

    for (const event of events) {
        if (
            typeof event !== 'object' ||
            event === null ||
            !('from' in event) ||
            !('to' in event) ||
            event.from === '' ||
            event.to === '' ||
            !Number.isFinite(event.ts)
        ) {
            continue;
        }

        if (event.ts <= now && event.ts >= now - windowMs) {
            const key = JSON.stringify([event.from, event.to]);
            if (!seen.has(key)) {
                seen.add(key);
                result.push({ from: event.from, to: event.to });
            }
        }
    }

    return result;
}
