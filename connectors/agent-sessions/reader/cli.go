package main

import (
	"path/filepath"
	"strings"

	"go.kenn.io/agentsview/internal/parser"
)

// Match only the exact transcript layouts. In particular, never treat a Kimi
// worker beneath agents/<child> as part of the user's own session.
func cliSource(path string) (parser.AgentType, string) {
	if !filepath.IsAbs(path) || filepath.Clean(path) != path {
		return "", ""
	}
	dir, name := filepath.Split(path)
	dir = filepath.Clean(dir)
	if filepath.Base(dir) == "chats" && strings.HasPrefix(name, "session-") &&
		(strings.HasSuffix(name, ".json") || strings.HasSuffix(name, ".jsonl")) {
		project := filepath.Dir(dir)
		tmp := filepath.Dir(project)
		root := filepath.Dir(tmp)
		if filepath.Base(root) == ".gemini" && filepath.Base(tmp) == "tmp" &&
			!strings.HasPrefix(filepath.Base(project), ".") {
			return parser.AgentGemini, root
		}
	}
	if name == "wire.jsonl" {
		if filepath.Base(filepath.Dir(dir)) == "agents" {
			if filepath.Base(dir) != "main" {
				return "", ""
			}
			dir = filepath.Dir(filepath.Dir(dir))
		}
		workspace := filepath.Dir(dir)
		root := filepath.Dir(workspace)
		app := filepath.Base(filepath.Dir(root))
		if (app == ".kimi" || app == ".kimi-code") && filepath.Base(root) == "sessions" &&
			parser.IsValidSessionID(filepath.Base(dir)) && parser.IsValidSessionID(filepath.Base(workspace)) {
			return parser.AgentKimi, root
		}
	}
	return "", ""
}

// The reader may receive a Foundation-normalized /var or /tmp path in a temporary
// home. Reject redirection through links within a selected transcript tree.
func regularCLIPath(path string) bool {
	real, err := filepath.EvalSymlinks(path)
	systemAlias := strings.HasPrefix(path, "/var/") || strings.HasPrefix(path, "/tmp/")
	return err == nil && (real == path || (systemAlias && real == "/private"+path))
}

// The two formats can revise earlier messages or put several records in one
// JSON object. Reuse the same filtered dialogue for activity and capture.
func cliPromptTimes(path string, agent parser.AgentType) ([]float64, bool) {
	result := read(request{Agent: string(agent), Path: path})
	if result.State != "ok" && result.State != "skip" {
		return nil, false
	}
	times := make([]float64, 0)
	for _, session := range result.Sessions {
		for _, m := range session.Turns {
			if m.Role == "user" && m.At != nil && visiblePrompt(m.Text) {
				times = append(times, *m.At)
			}
		}
	}
	return times, true
}
