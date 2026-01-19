import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/prediction_response.dart';

class ApiService {
  static const String baseUrl = 'http://localhost:5001';

  static Future<PredictionResponse> predict({
    required String disease,
    required Map<String, dynamic> features,
  }) async {
    final uri = Uri.parse('$baseUrl/predict');

    final resp = await http.post(
      uri,
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'disease': disease,
        'features': features,
      }),
    );

    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      final json = jsonDecode(resp.body) as Map<String, dynamic>;
      return PredictionResponse.fromJson(json);
    }

    try {
      final json = jsonDecode(resp.body) as Map<String, dynamic>;
      throw Exception(json['error']?.toString() ?? 'Request failed');
    } catch (_) {
      throw Exception('Request failed (${resp.statusCode})');
    }
  }
}
