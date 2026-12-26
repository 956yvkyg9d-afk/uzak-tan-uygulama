import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

void main() => runApp(MaterialApp(
    title: 'Uzak Masaüstü',
    theme: ThemeData(colorSchemeSeed: const Color(0xFF0B6E8A)),
    home: const Giris()));

class Giris extends StatefulWidget {
  const Giris({super.key});
  @override
  State<Giris> createState() => _GirisState();
}

class _GirisState extends State<Giris> {
  final adres = TextEditingController();
  WebViewController? web;

  void baglan() {
    var a = adres.text.trim().replaceFirst(RegExp(r'^https?://'), '');
    if (a.isEmpty) return;
    if (!a.contains(':')) a = '$a:8765';
    setState(() => web = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..loadRequest(Uri.parse('http://$a')));
  }

  @override
  Widget build(BuildContext context) {
    if (web != null) {
      return Scaffold(
        appBar: AppBar(
            toolbarHeight: 36,
            leading: BackButton(onPressed: () => setState(() => web = null))),
        body: SafeArea(child: WebViewWidget(controller: web!)),
      );
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Uzak Masaüstü')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(children: [
          TextField(
              controller: adres,
              keyboardType: TextInputType.url,
              onSubmitted: (_) => baglan(),
              decoration: const InputDecoration(
                  labelText: 'Bilgisayar adresi', hintText: '192.168.1.20')),
          const SizedBox(height: 16),
          FilledButton(onPressed: baglan, child: const Text('Bağlan')),
        ]),
      ),
    );
  }
}
