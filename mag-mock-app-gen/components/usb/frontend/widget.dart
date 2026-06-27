import 'package:flutter/material.dart';

class UsbWidget extends StatefulWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;

  const UsbWidget({super.key, required this.name, required this.onSend, this.state});

  @override
  State<UsbWidget> createState() => _UsbWidgetState();
}

class _UsbWidgetState extends State<UsbWidget> {
  final List<String> _lines = [];
  final ScrollController _scroll = ScrollController();

  @override
  void didUpdateWidget(UsbWidget oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.state?['event'] == 'log') {
      final msg = widget.state?['message'] as String?;
      if (msg != null) {
        setState(() {
          _lines.add(msg);
          if (_lines.length > 200) _lines.removeAt(0);
        });
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
        });
      }
    }
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 120,
      decoration: BoxDecoration(
        color: Colors.black,
        borderRadius: BorderRadius.circular(4),
      ),
      child: ListView.builder(
        controller: _scroll,
        padding: const EdgeInsets.all(6),
        itemCount: _lines.length,
        itemBuilder: (_, i) => Text(
          _lines[i],
          style: const TextStyle(color: Colors.greenAccent, fontSize: 11, fontFamily: 'monospace'),
        ),
      ),
    );
  }
}
