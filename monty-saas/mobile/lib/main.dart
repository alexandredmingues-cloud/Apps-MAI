import 'package:flutter/material.dart';

import 'app/app.dart';
import 'app/url_strategy.dart';

export 'app/app.dart';
export 'app/app_routes.dart';
export 'app/splash_screen.dart';
export 'app/theme.dart';
export 'core/network/api_client.dart';
export 'features/auth/application/session_controller.dart';
export 'features/auth/data/session_repository.dart';
export 'features/auth/domain/session.dart';
export 'features/auth/presentation/login_screen.dart';
export 'features/auth/presentation/register_screen.dart';
export 'features/crm/domain/crm_api_models.dart';
export 'features/crm/presentation/contact_detail_screen.dart';
export 'features/crm/presentation/crm_screen.dart';
export 'features/home/presentation/home_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  configureUrlStrategy();
  runApp(const MonAgentApp());
}
