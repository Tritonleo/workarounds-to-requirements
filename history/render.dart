import 'dart:convert';
import 'dart:io';
import 'package:markdown/markdown.dart' as md;

void main() {
  var json = const JsonCodec();
  var inputs = json.decode(new File('input.json').readAsStringSync());
  var results = [];
  for (var text in inputs) {
    try {
      results.add(md.markdownToHtml(text));
    } catch (_) {
      results.add(null);
    }
  }
  stdout.write(json.encode(results));
}
