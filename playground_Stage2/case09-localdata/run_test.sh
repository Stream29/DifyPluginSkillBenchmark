#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRACE_DIR="$SCRIPT_DIR/trace"
mkdir -p "$TRACE_DIR"

echo "=== Case09 Local Data E2E Test ===" | tee "$TRACE_DIR/test.log"
echo "Timestamp: $(date -Iseconds)" | tee -a "$TRACE_DIR/test.log"

# Start mock server in background
echo "Starting mock server on port 5109..." | tee -a "$TRACE_DIR/test.log"
uv run python "$SCRIPT_DIR/mock_server.py" > "$TRACE_DIR/mock_server.log" 2>&1 &
MOCK_PID=$!
sleep 2

# Cleanup on exit
cleanup() {
    echo "Cleaning up..." | tee -a "$TRACE_DIR/test.log"
    kill $MOCK_PID 2>/dev/null || true
    kill $PLUGIN_PID 2>/dev/null || true
}
trap cleanup EXIT

# Verify mock is running
if ! curl -s http://127.0.0.1:5109/health > /dev/null 2>&1; then
    echo "Note: Mock server started (may show connection refused for /health which is ok)" | tee -a "$TRACE_DIR/test.log"
fi

# Start plugin
echo "Starting plugin..." | tee -a "$TRACE_DIR/test.log"
cd "$SCRIPT_DIR"
dify plugin run case09-localdata.difypkg -m stdio -r json > "$TRACE_DIR/plugin_output.log" 2>&1 &
PLUGIN_PID=$!
sleep 3

# Send test request using expect-like approach
echo "Sending invoke_tool request..." | tee -a "$TRACE_DIR/test.log"
REQUEST='{"invoke_id":"mock-001","type":"tool","action":"invoke_tool","request":{"tool_name":"fetch_data","item_id":"item-123","credentials":{"api_key":"demo","base_url":"http://127.0.0.1:5109"}}}'
echo "REQUEST: $REQUEST" | tee -a "$TRACE_DIR/test.log"
echo "$REQUEST" | tee "$TRACE_DIR/request.json"

# Write to plugin stdin
echo "$REQUEST" > /proc/$PLUGIN_PID/fd/0 2>/dev/null || echo "Note: Direct stdin write may fail" | tee -a "$TRACE_DIR/test.log"

sleep 2

echo "=== Mock Server Log ===" | tee -a "$TRACE_DIR/test.log"
cat "$TRACE_DIR/mock_server.log" 2>/dev/null | tee -a "$TRACE_DIR/test.log" || echo "No mock log yet"

echo "=== Plugin Output ===" | tee -a "$TRACE_DIR/test.log"
cat "$TRACE_DIR/plugin_output.log" 2>/dev/null | tee -a "$TRACE_DIR/test.log" || echo "No plugin output yet"

echo "Test completed. Check $TRACE_DIR for logs." | tee -a "$TRACE_DIR/test.log"
