import http from 'k6/http';
import { Trend } from 'k6/metrics';

const samples = new Trend('lab_request_ms', true);
const topics = JSON.parse(__ENV.TOPICS);
export const options = {
    scenarios: {
        pilot: {executor: 'shared-iterations', vus: 1, iterations: topics.length, maxDuration: '2m'},
    },
};

export default function () {
    const topic = topics[__ITER];
    const before = Date.now();
    const response = http.post(__ENV.TARGET + '/generate', JSON.stringify({topic}), {
        headers: {'Content-Type': 'application/json', 'X-Lab-Scenario': __ENV.SCENARIO},
        timeout: '3s',
    });
    const elapsed = Date.now() - before;
    let cause = 'unexpected';
    try {
        const data = response.json();
        if (response.status === 200 && data.material === topic && Object.keys(data).length === 1) {
            cause = 'valid';
        } else {
            cause = typeof data.detail === 'string' ? data.detail : data.detail.cause;
        }
    } catch (_) { /* Keep non-JSON and connection failures in the denominator. */ }
    samples.add(elapsed, {index: String(__ITER), cause: cause || 'unexpected',
                          status: String(response.status)});
}
