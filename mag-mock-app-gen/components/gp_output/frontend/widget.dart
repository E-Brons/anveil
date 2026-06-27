import 'package:flutter/material.dart';

class GpOutputWidget extends StatelessWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;

  const GpOutputWidget({super.key, required this.name, required this.onSend, this.state});

  @override
  Widget build(BuildContext context) {
    final bool on = state?['value'] == true;
    return Padding(
      padding: const EdgeInsets.all(4),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 24,
            height: 24,
            decoration: BoxDecoration(
              color: on ? Colors.amber : Colors.grey.shade400,
              border: Border.all(color: Colors.black26),
            ),
          ),
          const SizedBox(height: 2),
          Text(name, style: const TextStyle(fontSize: 9)),
        ],
      ),
    );
  }
}
