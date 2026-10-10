import 'package:flutter/material.dart';
import '../../core/constants/kutub_constants.dart';
import '../../core/theme/app_colors.dart';
import '../widgets/book_showcase_card.dart';

class HomeScreen extends StatefulWidget {
  final Function(int) onNavigateTab;

  const HomeScreen({super.key, required this.onNavigateTab});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final PageController _pageController = PageController();
  int _currentSlide = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: AppColors.darkBg.withOpacity(0.95),
        elevation: 0,
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.darkSurface,
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: AppColors.darkBorder),
              ),
              child: const Icon(Icons.home_outlined, color: AppColors.amberGold, size: 20),
            ),
            const SizedBox(width: 10),
            RichText(
              text: const TextSpan(
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                children: [
                  TextSpan(text: 'saung', style: TextStyle(color: AppColors.textLight)),
                  TextSpan(text: 'hadis', style: TextStyle(color: AppColors.amberGold)),
                ],
              ),
            ),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.search, color: AppColors.textLight),
            onPressed: () => widget.onNavigateTab(1), // Pindah ke tab Cari
          ),
          IconButton(
            icon: const Icon(Icons.light_mode_outlined, color: AppColors.textMuted),
            onPressed: () {},
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            const SizedBox(height: 12),
            // Hero Title
            const Text(
              'Mau mencari hadis apa hari ini?',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w800,
                color: AppColors.textLight,
                letterSpacing: -0.3,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Telusuri 62.000+ hadis nabawi dengan matan Arab otentik & terjemahan mu‘tamad.',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 13,
                color: AppColors.textMuted,
                height: 1.5,
              ),
            ),
            const SizedBox(height: 20),

            // Native Search Input Bar
            InkWell(
              onTap: () => widget.onNavigateTab(1),
              borderRadius: BorderRadius.circular(14),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                decoration: BoxDecoration(
                  color: AppColors.darkSurface,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppColors.darkBorder, width: 2),
                ),
                child: Row(
                  children: [
                    const Icon(Icons.search, color: AppColors.textMuted, size: 20),
                    const SizedBox(width: 10),
                    const Expanded(
                      child: Text(
                        'Cari hadis dalam teks Arab, topik...',
                        style: TextStyle(color: AppColors.textMuted, fontSize: 13),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      decoration: BoxDecoration(
                        color: AppColors.amberGold,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Text(
                        'Cari Hadis',
                        style: TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 32),

            // Section: Kutubut Tis'ah Carousel
            const Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'Pilih Kitab yang Ingin Kamu Pelajari',
                style: TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: AppColors.textLight,
                ),
              ),
            ),
            const SizedBox(height: 4),
            const Align(
              alignment: Alignment.centerLeft,
              child: Text(
                'Setiap kitab punya keistimewaan tersendiri. Geser untuk melihat koleksi lainnya.',
                style: TextStyle(
                  fontSize: 12,
                  color: AppColors.textMuted,
                  height: 1.4,
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Carousel PageView (Swipeable Native)
            SizedBox(
              height: 320,
              child: PageView.builder(
                controller: _pageController,
                itemCount: KutubConstants.canonicalBooks.length,
                onPageChanged: (idx) {
                  setState(() => _currentSlide = idx);
                },
                itemBuilder: (context, index) {
                  final book = KutubConstants.canonicalBooks[index];
                  return Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 2),
                    child: BookShowcaseCard(
                      book: book,
                      index: index,
                      onTap: () {
                        // Open Kitab detail
                      },
                    ),
                  );
                },
              ),
            ),
            const SizedBox(height: 14),

            // Capsule Indicators
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(
                KutubConstants.canonicalBooks.length,
                (i) => AnimatedContainer(
                  duration: const Duration(milliseconds: 250),
                  margin: const EdgeInsets.symmetric(horizontal: 3),
                  width: _currentSlide == i ? 22 : 6,
                  height: 6,
                  decoration: BoxDecoration(
                    color: _currentSlide == i ? AppColors.amberGold : AppColors.darkBorder,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
              ),
            ),
            const SizedBox(height: 28),

            // Maktabah Banner Gateway
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: AppColors.darkSurface,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: AppColors.emeraldPrimary.withOpacity(0.3)),
              ),
              child: Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppColors.emeraldPrimary.withOpacity(0.12),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(Icons.menu_book, color: AppColors.emeraldPrimary, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: const [
                        Text(
                          'Perpustakaan Kitab Turats',
                          style: TextStyle(
                            color: AppColors.textLight,
                            fontWeight: FontWeight.bold,
                            fontSize: 14,
                          ),
                        ),
                        SizedBox(height: 2),
                        Text(
                          '135 koleksi matan, syarah & musthalah klasik.',
                          style: TextStyle(color: AppColors.textMuted, fontSize: 11.5),
                        ),
                      ],
                    ),
                  ),
                  const Icon(Icons.arrow_forward_ios, size: 14, color: AppColors.textMuted),
                ],
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}
