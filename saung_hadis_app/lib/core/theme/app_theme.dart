import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:saung_hadis_app/core/theme/app_colors.dart';

class AppTheme {
  static ThemeData get darkTheme {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: AppColors.darkBg,
      colorScheme: const ColorScheme.dark(
        primary: AppColors.amberGold,
        secondary: AppColors.emeraldPrimary,
        surface: AppColors.darkSurface,
        background: AppColors.darkBg,
      ),
      textTheme: TextTheme(
        headlineMedium: GoogleFonts.plusJakartaSans(
          fontSize: 22,
          fontWeight: FontWeight.w800,
          color: AppColors.textLight,
          letterSpacing: -0.5,
        ),
        titleMedium: GoogleFonts.plusJakartaSans(
          fontSize: 16,
          fontWeight: FontWeight.w700,
          color: AppColors.textLight,
        ),
        bodyMedium: GoogleFonts.plusJakartaSans(
          fontSize: 14,
          color: AppColors.textSecondary,
          height: 1.6,
        ),
        bodySmall: GoogleFonts.plusJakartaSans(
          fontSize: 12,
          color: AppColors.textMuted,
        ),
      ),
      cardTheme: const CardThemeData(
        color: AppColors.darkSurface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          side: BorderSide(color: AppColors.darkBorder, width: 1),
          borderRadius: BorderRadius.all(Radius.circular(16)),
        ),
      ),
    );
  }

  /// TextStyle khusus Teks Arab berharakat lega (Amiri)
  static TextStyle arabicTextStyle({double fontSize = 22, Color? color}) {
    return GoogleFonts.amiri(
      fontSize: fontSize,
      height: 1.85,
      fontWeight: FontWeight.bold,
      color: color ?? AppColors.amberGlow,
    );
  }
}
