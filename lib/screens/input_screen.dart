import 'package:flutter/material.dart';

import '../services/api_service.dart';
import 'result_screen.dart';

class InputFieldSpec {
  final String keyName;
  final String label;
  final bool isNumeric;
  final List<String>? options;

  const InputFieldSpec({
    required this.keyName,
    required this.label,
    required this.isNumeric,
    this.options,
  });
}

class InputScreen extends StatefulWidget {
  final String disease;

  const InputScreen({super.key, required this.disease});

  @override
  State<InputScreen> createState() => _InputScreenState();
}

class _InputScreenState extends State<InputScreen> {
  final _formKey = GlobalKey<FormState>();
  bool _loading = false;

  final Map<String, TextEditingController> _controllers = {};
  final Map<String, String> _dropdownValues = {};

  @override
  void dispose() {
    for (final c in _controllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  static const Map<String, String> diseaseLabels = {
    'diabetes': 'Diabetes',
    'heart': 'Heart Disease',
    'kidney': 'Kidney Disease',
    'liver': 'Liver Disease',
  };

  List<InputFieldSpec> get _fields {
    const common = [
      InputFieldSpec(keyName: 'age', label: 'Age', isNumeric: true),
      InputFieldSpec(
        keyName: 'gender',
        label: 'Gender',
        isNumeric: false,
        options: ['Male', 'Female'],
      ),
      InputFieldSpec(keyName: 'height_cm', label: 'Height (cm)', isNumeric: true),
      InputFieldSpec(keyName: 'weight_kg', label: 'Weight (kg)', isNumeric: true),
      InputFieldSpec(keyName: 'bmi', label: 'BMI', isNumeric: true),
    ];

    if (widget.disease == 'diabetes') {
      return [
        ...common,
        const InputFieldSpec(keyName: 'glucose', label: 'Glucose', isNumeric: true),
        const InputFieldSpec(
          keyName: 'blood_pressure',
          label: 'Blood Pressure',
          isNumeric: true,
        ),
        const InputFieldSpec(keyName: 'insulin', label: 'Insulin', isNumeric: true),
        const InputFieldSpec(
          keyName: 'skin_thickness',
          label: 'Skin Thickness',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'pregnancies',
          label: 'Pregnancies',
          isNumeric: true,
        ),
      ];
    }

    if (widget.disease == 'heart') {
      return [
        ...common,
        const InputFieldSpec(
          keyName: 'resting_bp',
          label: 'Resting Blood Pressure',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'cholesterol',
          label: 'Cholesterol',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'max_heart_rate',
          label: 'Max Heart Rate',
          isNumeric: true,
        ),
        const InputFieldSpec(keyName: 'oldpeak', label: 'Oldpeak', isNumeric: true),
        const InputFieldSpec(
          keyName: 'chest_pain_type',
          label: 'Chest Pain Type',
          isNumeric: false,
          options: ['TA', 'ATA', 'NAP', 'ASY'],
        ),
        const InputFieldSpec(
          keyName: 'fasting_bs',
          label: 'Fasting Blood Sugar (0/1)',
          isNumeric: false,
          options: ['0', '1'],
        ),
        const InputFieldSpec(
          keyName: 'resting_ecg',
          label: 'Resting ECG',
          isNumeric: false,
          options: ['Normal', 'ST', 'LVH'],
        ),
        const InputFieldSpec(
          keyName: 'exercise_angina',
          label: 'Exercise Angina',
          isNumeric: false,
          options: ['N', 'Y'],
        ),
        const InputFieldSpec(
          keyName: 'st_slope',
          label: 'ST Slope',
          isNumeric: false,
          options: ['Up', 'Flat', 'Down'],
        ),
      ];
    }

    if (widget.disease == 'kidney') {
      return [
        ...common,
        const InputFieldSpec(
          keyName: 'blood_urea',
          label: 'Blood Urea',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'serum_creatinine',
          label: 'Serum Creatinine',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'hemoglobin',
          label: 'Hemoglobin',
          isNumeric: true,
        ),
        const InputFieldSpec(keyName: 'sodium', label: 'Sodium', isNumeric: true),
        const InputFieldSpec(
          keyName: 'potassium',
          label: 'Potassium',
          isNumeric: true,
        ),
        const InputFieldSpec(
          keyName: 'hypertension',
          label: 'Hypertension',
          isNumeric: false,
          options: ['no', 'yes'],
        ),
        const InputFieldSpec(
          keyName: 'diabetes_mellitus',
          label: 'Diabetes Mellitus',
          isNumeric: false,
          options: ['no', 'yes'],
        ),
      ];
    }

    return [
      ...common,
      const InputFieldSpec(
        keyName: 'total_bilirubin',
        label: 'Total Bilirubin',
        isNumeric: true,
      ),
      const InputFieldSpec(
        keyName: 'direct_bilirubin',
        label: 'Direct Bilirubin',
        isNumeric: true,
      ),
      const InputFieldSpec(
        keyName: 'alkaline_phosphatase',
        label: 'Alkaline Phosphatase',
        isNumeric: true,
      ),
      const InputFieldSpec(
        keyName: 'alamine_aminotransferase',
        label: 'Alamine Aminotransferase',
        isNumeric: true,
      ),
      const InputFieldSpec(
        keyName: 'aspartate_aminotransferase',
        label: 'Aspartate Aminotransferase',
        isNumeric: true,
      ),
      const InputFieldSpec(
        keyName: 'total_proteins',
        label: 'Total Proteins',
        isNumeric: true,
      ),
      const InputFieldSpec(keyName: 'albumin', label: 'Albumin', isNumeric: true),
      const InputFieldSpec(
        keyName: 'ag_ratio',
        label: 'A/G Ratio',
        isNumeric: true,
      ),
    ];
  }

  TextEditingController _controllerFor(String keyName) {
    return _controllers.putIfAbsent(keyName, () => TextEditingController());
  }

  String _labelForDisease(String disease) {
    return diseaseLabels[disease] ?? disease;
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    final Map<String, dynamic> features = {};

    for (final f in _fields) {
      if (f.options != null) {
        features[f.keyName] = _dropdownValues[f.keyName];
      } else {
        final txt = _controllerFor(f.keyName).text.trim();
        features[f.keyName] = double.parse(txt);
      }
    }

    setState(() => _loading = true);
    try {
      final result = await ApiService.predict(
        disease: widget.disease,
        features: features,
      );

      if (!mounted) return;
      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => ResultScreen(
            diseaseLabel: _labelForDisease(widget.disease),
            response: result,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString())),
      );
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final diseaseLabel = _labelForDisease(widget.disease);

    return Scaffold(
      appBar: AppBar(
        title: Text('$diseaseLabel Inputs'),
      ),
      body: SafeArea(
        child: Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                elevation: 0,
                color: Theme.of(context).colorScheme.surfaceContainerHighest,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        'Enter details',
                        style: Theme.of(context)
                            .textTheme
                            .titleMedium
                            ?.copyWith(fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 12),
                      ..._fields.map((f) {
                        if (f.options != null) {
                          _dropdownValues.putIfAbsent(
                            f.keyName,
                            () => f.options!.first,
                          );

                          return Padding(
                            padding: const EdgeInsets.only(bottom: 12),
                            child: DropdownButtonFormField<String>(
                              value: _dropdownValues[f.keyName],
                              items: f.options!
                                  .map(
                                    (o) => DropdownMenuItem(
                                      value: o,
                                      child: Text(o),
                                    ),
                                  )
                                  .toList(),
                              onChanged: (v) {
                                if (v == null) return;
                                setState(() => _dropdownValues[f.keyName] = v);
                              },
                              decoration: InputDecoration(
                                border: const OutlineInputBorder(),
                                labelText: f.label,
                              ),
                            ),
                          );
                        }

                        return Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: TextFormField(
                            controller: _controllerFor(f.keyName),
                            keyboardType: const TextInputType.numberWithOptions(
                              decimal: true,
                              signed: false,
                            ),
                            decoration: InputDecoration(
                              border: const OutlineInputBorder(),
                              labelText: f.label,
                            ),
                            validator: (v) {
                              final s = (v ?? '').trim();
                              if (s.isEmpty) return 'Required';
                              final parsed = double.tryParse(s);
                              if (parsed == null) return 'Enter a number';
                              return null;
                            },
                          ),
                        );
                      }),
                      const SizedBox(height: 8),
                      FilledButton(
                        onPressed: _loading ? null : _submit,
                        child: _loading
                            ? const SizedBox(
                                height: 18,
                                width: 18,
                                child: CircularProgressIndicator(strokeWidth: 2),
                              )
                            : const Text('Predict'),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
