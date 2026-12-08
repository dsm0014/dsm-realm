export function parcelsFor(repos) {
    if (!Array.isArray(repos)) {
        return [];
    }
    return repos
        .filter(({ pr }) => pr !== null)
        .filter(({ pr }) => pr.state === 'open' && typeof pr.url === 'string')
        .map(({ repo, pr }) => ({ repo, url: pr.url }));
}
