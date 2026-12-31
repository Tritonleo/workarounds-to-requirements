// In-memory compatibility probe. No daemon, container, network or filesystem endpoints.
package main

import (
	"context"
	"fmt"
	"github.com/moby/moby/v2/daemon/config"
	"github.com/moby/moby/v2/daemon/server/middleware"
	"net/http"
	"net/http/httptest"
)

func main() {
	for m := 23; m <= 54; m++ {
		version := fmt.Sprintf("1.%d", m)
		floors := []string{config.Default}
		for v := 24; v <= 44; v++ {
			floors = append(floors, fmt.Sprintf("1.%d", v))
		}
		for i, minimum := range floors {
			v, err := middleware.NewVersionMiddleware("probe", config.MaxAPIVersion, minimum)
			if err != nil {
				panic(err)
			}
			called := false
			mark := func(context.Context, http.ResponseWriter, *http.Request, map[string]string) error {
				called = true
				return nil
			}
			err = v.WrapHandler(mark)(context.Background(), httptest.NewRecorder(), nil, map[string]string{"version": version})
			if (err == nil) != called {
				panic("Inconsistent verdict")
			}
			fmt.Printf("%t,%s,%s,%s,%t\n", i == 0, minimum, config.MaxAPIVersion, version, called)
		}
	}
}
