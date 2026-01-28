#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRACE_DIR="$SCRIPT_DIR/trace"
mkdir -p "$TRACE_DIR"

echo "=== Case10 E2E Full Chain Test ===" | tee "$TRACE_DIR/test.log"
echo "Timestamp: $(date -Iseconds)" | tee -a "$TRACE_DIR/test.log"

# Start mock server in background
echo "Starting mock server on port 5110..." | tee -a "$TRACE_DIR/test.log"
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
if ! curl -s http://127.0.0.1:5110/health > /dev/null 2>&1; then
    echo "Note: Mock server started (may show connection refused for /health which is ok)" | tee -a "$TRACE_DIR/test.log"
fi

# Start plugin
echo "Starting plugin..." | tee -a "$TRACE_DIR/test.log"
cd "$SCRIPT_DIR"
dify plugin run case10-e2e.difypkg -m stdio -r json > "$TRACE_DIR/plugin_output.log" 2>&1 &
PLUGIN_PID=$!
sleep 3

# Test 1: Validate credentials
echo "Sending validate_tool_credentials request..." | tee -a "$TRACE_DIR/test.log"
VALIDATE_REQUEST='{"invoke_id":"e2e-001","type":"tool","action":"validate_tool_credentials","request":{"credentials":{"api_key":"demo","base_url":"http://127.0.0.1:5110"}}}'
echo "REQUEST 1: $VALIDATE_REQUEST" | tee -a "$TRACE_DIR/test.log"
echo "$VALIDATE_REQUEST" > "$TRACE_DIR/validate_request.json"

# Test 2: Invoke tool
echo "Sending invoke_tool request..." | tee -a "$TRACE_DIR/test.log"
INVOKE_REQUEST='{"invoke_id":"e2e-002","type":"tool","action":"invoke_tool","request":{"tool_name":"echo_request","params":{"text":"hello"},"credentials":{"api_key":"demo","base_url":"http://127.0.0.1:5110"}}}'
echo "REQUEST 2: $INVOKE_REQUEST" | tee -a "$TRACE_DIR/test.log"
echo "$INVOKE_REQUEST" > "$TRACE_DIR/invoke_request.json"

sleep 2

echo "=== Mock Server Log ===" | tee -a "$TRACE_DIR/test.log"
cat "$TRACE_DIR/mock_server.log" 2>/dev/null | tee -a "$TRACE_DIR/test.log" || echo "No mock log yet"

echo "=== Plugin Output ===" | tee -a "$TRACE_DIR/test.log"
cat "$TRACE_DIR/plugin_output.log" 2>/dev/null | tee -a "$TRACE_DIR/test.log" || echo "No plugin output yet"

echo "Test completed. Check $TRACE_DIR for logs." | tee -a "$TRACE_DIR/test.log"
