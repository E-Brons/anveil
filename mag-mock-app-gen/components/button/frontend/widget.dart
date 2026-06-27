import 'package:flutter/material.dart';
import 'dart:convert';

class ButtonWidget extends StatefulWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;

  const ButtonWidget({super.key, required this.name, required this.onSend, this.state});

  @override
  State<ButtonWidget> createState() => _ButtonWidgetState();
}

class _ButtonWidgetState extends State<ButtonWidget> {
  bool _pressed = false;

  void _press() {
    setState(() => _pressed = true);
    widget.onSend({"type": "input", "component": widget.name, "event": "press"});
  }

  void _release() {
    setState(() => _pressed = false);
    widget.onSend({"type": "input", "component": widget.name, "event": "release"});
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(4),
      child: GestureDetector(
        onTapDown: (_) => _press(),
        onTapUp: (_) => _release(),
        onTapCancel: _release,
        child: Container(
          width: 72,
          height: 40,
          decoration: BoxDecoration(
            color: _pressed ? Colors.indigo : Colors.indigo.shade100,
            borderRadius: BorderRadius.circular(8),
            border: Border.all(color: Colors.indigo.shade700),
          ),
          alignment: Alignment.center,
          child: Text(
            widget.name,
            style: TextStyle(
              fontSize: 10,
              color: _pressed ? Colors.white : Colors.indigo.shade900,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ),
    );
  }
}
