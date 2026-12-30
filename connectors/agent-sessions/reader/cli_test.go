package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func transcript(t *testing.T, relative, records string) string {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(root, relative)
	if err := os.MkdirAll(filepath.Dir(path), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, []byte(records), 0600); err != nil {
		t.Fatal(err)
	}
	return path
}

func assertCLI(t *testing.T, agent, path, id string) {
	t.Helper()
	r := read(request{Agent: agent, Path: path})
	if r.State != "ok" || len(r.Sessions) != 1 || r.Sessions[0].ID != id {
		t.Fatalf("Unexpected sessions: %+v", r)
	}
	b, err := json.Marshal(r)
	if err != nil || strings.Contains(string(b), "private") {
		t.Fatalf("Leaked hidden fields: %s", b)
	}
	turns := r.Sessions[0].Turns
	if len(turns) != 2 || turns[0].Role != "user" || turns[0].Text != "question" || turns[1].Role != "assistant" || turns[1].Text != "answer" {
		t.Fatalf("Unexpected dialogue: %+v", turns)
	}
	promptTimes := activity([]string{path})[path]
	if len(promptTimes) != 1 || promptTimes[0] != 1704067200 || turns[0].At == nil || *turns[0].At != promptTimes[0] {
		t.Fatalf("Unexpected prompt activity: %v", promptTimes)
	}
}

const geminiChat = `{
    "sessionId":"demo","startTime":"2024-01-01T00:00:00Z",
    "messages":[
        {"type":"user","timestamp":"2024-01-01T00:00:00Z","content":[{"text":"question"}]},
        {"type":"info","content":"private notice"},
        {"type":"gemini","thoughts":[{"description":"private thoughts"}],"toolCalls":[{"name":"read_file","args":{"file_path":"private file"}}],"content":[{"thought":true,"text":"private idea"},{"text":"answer"},{"functionResponse":{"response":{"output":"private result"}}}]}
    ]
}`

const geminiLines = `{"sessionId":"demo","startTime":"2024-01-01T00:00:00Z"}
{"type":"user","timestamp":"2024-01-01T00:00:00Z","content":"question"}
{"type":"gemini","id":"a","content":"private partial"}
{"type":"gemini","id":"a","content":"answer"}
`

const kimiLegacy = `{"timestamp":1704067200.0,"message":{"type":"TurnBegin","payload":{"user_input":[{"type":"text","text":"question"}]}}}
{"timestamp":1704067201.0,"message":{"type":"ContentPart","payload":{"type":"think","think":"private idea"}}}
{"timestamp":1704067202.0,"message":{"type":"ToolCall","payload":{"function":{"name":"ReadFile","arguments":"{}"}}}}
{"timestamp":1704067203.0,"message":{"type":"ContentPart","payload":{"type":"text","text":"answer"}}}
{"timestamp":1704067204.0,"message":{"type":"ToolResult","payload":{"return_value":{"output":"private result"}}}}
{"timestamp":1704067205.0,"message":{"type":"TurnEnd","payload":{}}}
`

const kimiModern = `{"time":1704067200000,"type":"turn.prompt","input":[{"type":"text","text":"question"}]}
{"time":1704067201000,"type":"context.append_loop_event","event":{"type":"content.part","part":{"type":"think","text":"private idea"}}}
{"time":1704067202000,"type":"context.append_loop_event","event":{"type":"content.part","part":{"type":"text","text":"answer"}}}
{"time":1704067203000,"type":"context.append_loop_event","event":{"type":"tool.call","name":"read","args":{"path":"private file"}}}
{"time":1704067204000,"type":"context.append_loop_event","event":{"type":"tool.result","result":{"output":"private result"}}}
`

func TestGeminiAndKimiCLI(t *testing.T) {
	for _, tc := range []struct{ agent, path, body, id string }{
		{"gemini", ".gemini/tmp/demo/chats/session-chat.json", geminiChat, "demo"},
		{"gemini", ".gemini/tmp/demo/chats/session-chat.jsonl", geminiLines, "demo"},
		{"kimi", ".kimi/sessions/project/abc/wire.jsonl", kimiLegacy, "project:abc"},
		{"kimi", ".kimi-code/sessions/project/abc/agents/main/wire.jsonl", kimiModern, "project:main:abc"},
	} {
		t.Run(tc.path, func(t *testing.T) {
			path := transcript(t, tc.path, tc.body)
			if err := os.WriteFile(filepath.Join(filepath.Dir(path), "state.json"), []byte(`{"custom_title":"private title"}`), 0600); err != nil {
				t.Fatal(err)
			}
			assertCLI(t, tc.agent, path, tc.id)
		})
	}
}

func TestSkipOtherCLIPaths(t *testing.T) {
	for _, tc := range []struct{ agent, path, body string }{
		{"gemini", ".gemini/tmp/demo/chats/backups/session-1.jsonl", geminiLines},
		{"gemini", ".gemini/tmp/demo/chats/settings.json", geminiChat},
		{"kimi", ".kimi/sessions/ws/abc/agents/child/wire.jsonl", kimiLegacy},
		{"kimi", ".kimi/sessions/ws/abc/log.jsonl", kimiLegacy},
	} {
		p := transcript(t, tc.path, tc.body)
		if result := read(request{Agent: tc.agent, Path: p}); result.State == "ok" || len(activity([]string{p})[p]) != 0 {
			t.Fatal("Read outside CLI scope", tc.path)
		}
	}
}

func TestTemporaryHomeAlias(t *testing.T) {
	if real, err := filepath.EvalSymlinks("/tmp"); err != nil || real != "/private/tmp" {
		t.Skip("No macOS temporary directory alias")
	}
	dir, err := os.MkdirTemp("/tmp", "agent-reader-")
	if err != nil {
		t.Fatal(err)
	}
	defer os.RemoveAll(dir)
	path := filepath.Join(dir, "session-demo.json")
	if err := os.WriteFile(path, []byte(geminiChat), 0600); err != nil {
		t.Fatal(err)
	}
	if !regularCLIPath(path) {
		t.Fatal("Rejected a file under the system alias")
	}
	link := filepath.Join(dir, "session-link.json")
	if err := os.Symlink(path, link); err != nil {
		t.Fatal(err)
	}
	if regularCLIPath(link) {
		t.Fatal("Accepted a linked transcript")
	}
}
