class PredictionResponse {
  final String prediction;
  final double confidence;
  final String riskLevel;
  final String bestModel;
  final List<String> importantFeatures;
  final String recommendation;

  const PredictionResponse({
    required this.prediction,
    required this.confidence,
    required this.riskLevel,
    required this.bestModel,
    required this.importantFeatures,
    required this.recommendation,
  });

  factory PredictionResponse.fromJson(Map<String, dynamic> json) {
    return PredictionResponse(
      prediction: (json['prediction'] ?? '').toString(),
      confidence: (json['confidence'] as num).toDouble(),
      riskLevel: (json['risk_level'] ?? '').toString(),
      bestModel: (json['best_model'] ?? '').toString(),
      importantFeatures: (json['important_features'] as List<dynamic>)
          .map((e) => e.toString())
          .toList(),
      recommendation: (json['recommendation'] ?? '').toString(),
    );
  }
}
