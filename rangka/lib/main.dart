import 'package:flutter/material.dart';

void main() => runApp(const Rangka());

class Rangka extends StatelessWidget {
  const Rangka({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      title: 'HakimDesk',
      debugShowCheckedModeBanner: false,
      home: Scaffold(
        backgroundColor: Color(0xFF0F3D5E),
        body: SafeArea(
          child: Center(
            child: Padding(
              padding: EdgeInsets.all(32),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text('HakimDesk',
                      style: TextStyle(color: Colors.white, fontSize: 32, fontWeight: FontWeight.bold)),
                  SizedBox(height: 12),
                  Text('Binaan rangka', style: TextStyle(color: Color(0xFFFFB74D), fontSize: 20)),
                  SizedBox(height: 24),
                  Text(
                    'Aplikasi ini hanya menguji cara pemasangan. Ia belum boleh mengawal PC.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Colors.white, fontSize: 16, height: 1.4),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
