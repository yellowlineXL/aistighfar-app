# يضيف ويدجت الآيفون (TasbihWidgetExtension) وملفات الإضافة إلى مشروع Xcode.
# يعمل مرة واحدة (يتخطى ما هو موجود). التشغيل: ruby scripts/ios-add-widget.rb
require 'xcodeproj'

ROOT = File.expand_path('../ios/App', __dir__)
project = Xcodeproj::Project.open(File.join(ROOT, 'App.xcodeproj'))
app = project.targets.find { |t| t.name == 'App' } or abort 'App target missing'

WIDGET_ID = 'com.yellowline.tasbih.widget'

def group_for(project, name)
  project.main_group.children.find { |g| g.respond_to?(:display_name) && g.display_name == name && g.is_a?(Xcodeproj::Project::Object::PBXGroup) } ||
    project.main_group.new_group(name, name)
end

def add_source(group, target, path)
  ref = group.files.find { |f| f.path == path } || group.new_reference(path)
  target.source_build_phase.add_file_reference(ref, true)
  ref
end

app_group = group_for(project, 'App')
shared_group = group_for(project, 'Shared')
widget_group = group_for(project, 'TasbihWidget')

# ملفات التطبيق
add_source(app_group, app, 'TasbihWidgetPlugin.swift')
add_source(app_group, app, 'MainViewController.swift')
app_group.files.find { |f| f.path == 'App.entitlements' } || app_group.new_reference('App.entitlements')
shared_ref = shared_group.files.find { |f| f.path == 'TasbihShared.swift' } || shared_group.new_reference('TasbihShared.swift')
app.source_build_phase.add_file_reference(shared_ref, true)

# هدف الويدجت
widget = project.targets.find { |t| t.name == 'TasbihWidgetExtension' }
unless widget
  widget = project.new_target(:app_extension, 'TasbihWidgetExtension', :ios, '17.0', nil, :swift)
  widget.product_reference.name = 'TasbihWidgetExtension.appex'
end
add_source(widget_group, widget, 'TasbihWidget.swift')
widget_group.files.find { |f| f.path == 'Info.plist' } || widget_group.new_reference('Info.plist')
widget_group.files.find { |f| f.path == 'TasbihWidget.entitlements' } || widget_group.new_reference('TasbihWidget.entitlements')
widget.source_build_phase.add_file_reference(shared_ref, true)
%w[WidgetKit SwiftUI AppIntents].each do |fw|
  widget.add_system_framework(fw) unless widget.frameworks_build_phase.files.any? { |f| f.display_name == "#{fw}.framework" }
end

widget.build_configurations.each do |c|
  s = c.build_settings
  s['PRODUCT_BUNDLE_IDENTIFIER'] = WIDGET_ID
  s['PRODUCT_NAME'] = '$(TARGET_NAME)'
  s['INFOPLIST_FILE'] = 'TasbihWidget/Info.plist'
  s['CODE_SIGN_ENTITLEMENTS'] = 'TasbihWidget/TasbihWidget.entitlements'
  s['IPHONEOS_DEPLOYMENT_TARGET'] = '17.0'
  s['TARGETED_DEVICE_FAMILY'] = '1'
  s['SWIFT_VERSION'] = '5.0'
  s['SKIP_INSTALL'] = 'YES'
  s['GENERATE_INFOPLIST_FILE'] = 'NO'
  s['LD_RUNPATH_SEARCH_PATHS'] = ['$(inherited)', '@executable_path/Frameworks', '@executable_path/../../Frameworks']
  s['MARKETING_VERSION'] = '1.0'
  s['CURRENT_PROJECT_VERSION'] = '1'
  s['ASSETCATALOG_COMPILER_WIDGET_BACKGROUND_COLOR_NAME'] = nil
  s['CODE_SIGN_STYLE'] = 'Automatic'
end

app.build_configurations.each do |c|
  c.build_settings['CODE_SIGN_ENTITLEMENTS'] = 'App/App.entitlements'
end

# تضمين الويدجت داخل التطبيق
app.add_dependency(widget) unless app.dependencies.any? { |d| d.target == widget }
embed = app.copy_files_build_phases.find { |p| p.name == 'Embed Foundation Extensions' }
unless embed
  embed = app.new_copy_files_build_phase('Embed Foundation Extensions')
  embed.symbol_dst_subfolder_spec = :plug_ins
end
unless embed.files.any? { |f| f.file_ref == widget.product_reference }
  bf = embed.add_file_reference(widget.product_reference, true)
  bf.settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }
end

project.save
puts 'OK: widget target added'

# توقيع Release يدوي (الشهادة وملفات التعريف ينشئها scripts/ios-signing.py في CI)
project = Xcodeproj::Project.open(File.join(ROOT, 'App.xcodeproj'))
{ 'App' => 'Tasbih AppStore App', 'TasbihWidgetExtension' => 'Tasbih AppStore Widget' }.each do |tname, profile|
  t = project.targets.find { |x| x.name == tname }
  t.build_configurations.each do |c|
    s = c.build_settings
    s['DEVELOPMENT_TEAM'] = 'ZP6255LFDS'
    if c.name == 'Release'
      s['CODE_SIGN_STYLE'] = 'Manual'
      s['CODE_SIGN_IDENTITY'] = 'Apple Distribution'
      s['PROVISIONING_PROFILE_SPECIFIER'] = profile
    else
      s['CODE_SIGN_STYLE'] = 'Automatic'
    end
  end
end
project.save
puts 'OK: signing settings'
