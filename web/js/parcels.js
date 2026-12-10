/* parcels.js - which villages show a parcel (spec 23): only a repository whose newest pull request is provably open.
 * Pure. `pr` is repos[].pr from the snapshot: null or absent (none known), or { state, url }; any state but 'open' shows nothing. */
export function parcelsFor(repos) {
    if (!Array.isArray(repos)) {
        return [];
    }
    return repos
        .filter((r) => r && typeof r === 'object' && r.pr && typeof r.pr === 'object')
        .filter(({ pr }) => pr.state === 'open' && typeof pr.url === 'string' && /^https:\/\//.test(pr.url))
        .map(({ repo, pr }) => ({ repo, url: pr.url }));
}
