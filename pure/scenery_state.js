/**
 * Determines if scenery should be enabled based on query parameters and accessibility mode.
 * Rules:
 * - Returns false if query contains 'scenery=0'
 * - Returns false if accessibilityMode is truthy and query does not contain 'scenery=1'
 * - Returns true in all other cases
 */
export function sceneryOn(search, accessibilityMode) {
    const params = new URLSearchParams(search);
    const v = params.get('scenery') || null;

    if (v === '0') {
        return false;
    }

    if (accessibilityMode && v !== '1') {
        return false;
    }

    return true;
}
