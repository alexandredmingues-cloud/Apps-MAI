import 'package:flutter/material.dart';

import 'theme.dart';

class SplashScreen extends StatelessWidget {
  const SplashScreen({super.key});

  @override
  Widget build(BuildContext context) => Scaffold(
        body: Center(
          child: Semantics(
            label: 'MON-AGENT, chargement de la session',
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                const Icon(Icons.apartment_rounded, size: 64, color: brandColor),
                const SizedBox(height: 16),
                Text(
                  'MON-AGENT',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                        color: brandColor,
                        fontWeight: FontWeight.w800,
                      ),
                ),
                const SizedBox(height: 8),
                const Text('L’humain avant tout.'),
                const SizedBox(height: 28),
                const CircularProgressIndicator(),
              ],
            ),
          ),
        ),
      );
}
