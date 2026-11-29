import 'package:flutter/material.dart';

abstract final class Breakpoints {
  static const double compact = 600;
  static const double medium = 900;
  static const double expanded = 1200;
}

bool isCompactWidth(double width) => width < Breakpoints.compact;

bool isExpandedWidth(double width) => width >= Breakpoints.medium;

int moduleColumns(double width) {
  if (width >= Breakpoints.expanded) return 3;
  if (width >= 760) return 2;
  return 1;
}

/// Centers content and applies responsive horizontal padding so forms and
/// lists stay readable on tablets and desktop web.
class AdaptivePage extends StatelessWidget {
  const AdaptivePage({
    required this.child,
    this.maxWidth = 1100,
    this.padding,
    super.key,
  });

  final Widget child;
  final double maxWidth;
  final EdgeInsetsGeometry? padding;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final horizontal = width >= Breakpoints.medium ? 32.0 : 16.0;
    return Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: maxWidth),
        child: Padding(
          padding: padding ?? EdgeInsets.fromLTRB(horizontal, 16, horizontal, 24),
          child: child,
        ),
      ),
    );
  }
}
