import 'package:flutter/material.dart';

class AdcInWidget extends StatefulWidget {
  final String name;
  final void Function(Map<String, dynamic>) onSend;
  final Map<String, dynamic>? state;
  final double vMin;
  final double vMax;

  const AdcInWidget({
    super.key,
    required this.name,
    required this.onSend,
    this.state,
    this.vMin = 3.0,
    this.vMax = 4.2,
  });

  @override
  State<AdcInWidget> createState() => _AdcInWidgetState();
}

class _AdcInWidgetState extends State<AdcInWidget> {
  late double _voltage;

  @override
  void initState() {
    super.initState();
    _voltage = (widget.vMin + widget.vMax) / 2;
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      child: Row(
        children: [
          Text(widget.name, style: const TextStyle(fontSize: 11)),
          const SizedBox(width: 8),
          Expanded(
            child: Slider(
              min: widget.vMin,
              max: widget.vMax,
              value: _voltage,
              onChanged: (v) {
                setState(() => _voltage = v);
                widget.onSend({
                  "type": "input",
                  "component": widget.name,
                  "event": "set_voltage",
                  "payload": v,
                });
              },
            ),
          ),
          SizedBox(
            width: 48,
            child: Text('${_voltage.toStringAsFixed(2)}V', style: const TextStyle(fontSize: 11)),
          ),
        ],
      ),
    );
  }
}
