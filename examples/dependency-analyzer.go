package main

import (
	"encoding/json"
	"fmt"
	"os/exec"
)

type Dependency struct {
	Name    string `json:"name"`
	Version string `json:"version"`
	Latest  string `json:"latest,omitempty"`
	Outdated bool `json:"outdated"`
}

func checkDependencies() error {
	// Run go list to get all dependencies
	cmd := exec.Command("go", "list", "-json", "all")
	output, err := cmd.Output()
	if err != nil {
		return err
	}

	var deps []Dependency
	err = json.Unmarshal(output, &deps)
	if err != nil {
		return err
	}

	fmt.Println("Dependency Analysis:")
	for _, dep := range deps {
		if dep.Outdated {
			fmt.Printf("⚠ %s: %s -> %s\n", dep.Name, dep.Version, dep.Latest)
		}
	}
	return nil
}

func main() {
	if err := checkDependencies(); err != nil {
		fmt.Printf("Error: %v\n", err)
	}
}
