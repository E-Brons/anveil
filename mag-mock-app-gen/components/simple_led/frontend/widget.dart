import 'package:flutter/material.dart';

class SimpleLedWidget extends StatelessWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;

  const SimpleLedWidget({super.key, required this.name, required this.onSend, this.state});

  Color _resolveColor(String colorName, bool on) {
    if (!on) return Colors.grey.shade400;
    switch (colorName.toLowerCase()) {
      case 'red':    return Colors.red;
      case 'green':  return Colors.green;
      case 'blue':   return Colors.blue;
      case 'yellow': return Colors.yellow.shade700;
      case 'purple': return const Color(0xFF800080);
      default:       return Colors.green;
    }
  }

  @override
  Widget build(BuildContext context) {
    final bool on = state?['value'] == true;
    final String colorName = state?['color'] as String? ?? 'green';
    return Padding(
      padding: const EdgeInsets.all(4),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 28,
            height: 28,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: _resolveColor(colorName, on),
              border: Border.all(color: Colors.black26),
              boxShadow: on
                  ? [BoxShadow(color: _resolveColor(colorName, true).withOpacity(0.5), blurRadius: 6)]
                  : null,
            ),
          ),
          const SizedBox(height: 2),
          Text(name, style: const TextStyle(fontSize: 9)),
        ],
      ),
    );
  }
}
