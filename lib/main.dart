import 'package:flutter/material.dart';

import 'screens/home_screen.dart';

void main() {
  runApp(const DiseasePredictorApp());
}

class DiseasePredictorApp extends StatelessWidget {
  const DiseasePredictorApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Disease Predictor',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: const HomeScreen(),
    );
  }
}
