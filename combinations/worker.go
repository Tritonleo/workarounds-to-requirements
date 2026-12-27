package main

import (
	"bytes"
	"github.com/yuin/goldmark"
	"github.com/yuin/goldmark/renderer/html"
	"io"
	"os"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func main() {
	src, err := io.ReadAll(os.Stdin)
	check(err)
	md := goldmark.New(goldmark.WithRendererOptions(html.WithUnsafe()))
	for _, line := range bytes.Split(src, []byte{0}) {
		if len(line) == 0 {
			continue
		}
		var buf bytes.Buffer
		check(md.Convert(line, &buf))
		buf.WriteByte(0)
		_, err = os.Stdout.Write(buf.Bytes())
		check(err)
	}
}
