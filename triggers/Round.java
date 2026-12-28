import java.io.*;
import java.nio.charset.StandardCharsets;
import org.commonmark.parser.Parser;
import org.commonmark.renderer.html.HtmlRenderer;

class Round {
    public static void main(String[] args) throws IOException {
        var parser = Parser.builder().build();
        var renderer = HtmlRenderer.builder().percentEncodeUrls(true).build();
        var writer = org.commonmark.renderer.markdown.MarkdownRenderer.builder().build();
        var text = new String(System.in.readAllBytes(), StandardCharsets.UTF_8);
        for (String input : text.split("\u0000", -1)) {
            if (input.isEmpty()) continue;
            System.out.print(renderer.render(parser.parse(writer.render(parser.parse(input)))));
            System.out.write(0);
        }
        System.out.flush();
    }
}
