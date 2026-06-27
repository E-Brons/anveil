import 'package:flutter/material.dart';

class PassivePiezoWidget extends StatefulWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;

  const PassivePiezoWidget({super.key, required this.name, required this.onSend, this.state});

  @override
  State<PassivePiezoWidget> createState() => _PassivePiezoWidgetState();
}

class _PassivePiezoWidgetState extends State<PassivePiezoWidget>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 400),
    );
  }

  @override
  void didUpdateWidget(PassivePiezoWidget oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.state?['event'] == 'beep') {
      _controller.forward(from: 0);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(4),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          AnimatedBuilder(
            animation: _controller,
            builder: (_, __) => Icon(
              Icons.volume_up,
              size: 32,
              color: Color.lerp(Colors.grey, Colors.orange, _controller.value),
            ),
          ),
          Text(widget.name, style: const TextStyle(fontSize: 9)),
        ],
      ),
    );
  }
}
