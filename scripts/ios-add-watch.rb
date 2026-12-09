# يضيف تطبيق Apple Watch (TasbihWatch) وتعقيدة وجه الساعة (TasbihWatchComplication)
# ومزامنة الجوال (WatchSync.swift) إلى مشروع Xcode. يتخطى ما هو موجود.
# التشغيل: ruby scripts/ios-add-watch.rb
require 'xcodeproj'

ROOT = File.expand_path('../ios/App', __dir__)
project = Xcodeproj::Project.open(File.join(ROOT, 'App.xcodeproj'))
app = project.targets.find { |t| t.name == 'App' } or abort 'App target missing'

WATCH_ID = 'com.yellowline.tasbih.watchkitapp'
COMPLICATION_ID = 'com.yellowline.tasbih.watchkitapp.complication'
TEAM = 'ZP6255LFDS'

def group_for(project, name)
  project.main_group.children.find { |g| g.is_a?(Xcodeproj::Project::Object::PBXGroup) && g.display_name == name } ||
    project.main_group.new_group(name, name)
end

def ref_for(group, path)
  group.files.find { |f| f.path == path } || group.new_reference(path)
end

def add_source(group, target, path)
  ref = ref_for(group, path)
  target.source_build_phase.add_file_reference(ref, true)
  ref
end

def add_frameworks(target, names)
  names.each do |fw|
    next if target.frameworks_build_phase.files.any? { |f| f.display_name == "#{fw}.framework" }
    target.add_system_framework(fw)
  end
end

def common_settings(t, bundle_id, plist, entitlements)
  t.build_configurations.each do |c|
    s = c.build_settings
    s['PRODUCT_BUNDLE_IDENTIFIER'] = bundle_id
    s['PRODUCT_NAME'] = '$(TARGET_NAME)'
    s['INFOPLIST_FILE'] = plist
    s['CODE_SIGN_ENTITLEMENTS'] = entitlements
    s['SDKROOT'] = 'watchos'
    s['WATCHOS_DEPLOYMENT_TARGET'] = '10.0'
    s['TARGETED_DEVICE_FAMILY'] = '4'
    s['SUPPORTED_PLATFORMS'] = 'watchos watchsimulator'
    s['SWIFT_VERSION'] = '5.0'
    s['SKIP_INSTALL'] = 'YES'
    s['GENERATE_INFOPLIST_FILE'] = 'NO'
    s['MARKETING_VERSION'] = '1.0'
    s['CURRENT_PROJECT_VERSION'] = '1'
    s['DEVELOPMENT_TEAM'] = TEAM
    s['CODE_SIGN_STYLE'] = 'Automatic'
    s.delete('IPHONEOS_DEPLOYMENT_TARGET')
  end
end

app_group = group_for(project, 'App')
shared_group = group_for(project, 'Shared')
watch_group = group_for(project, 'TasbihWatch')
comp_group = group_for(project, 'TasbihWatchComplication')

# ---- الجوال: مزامنة الساعة
add_source(app_group, app, 'WatchSync.swift')
add_frameworks(app, %w[WatchConnectivity])

# ---- تطبيق الساعة
watch = project.targets.find { |t| t.name == 'TasbihWatch' }
unless watch
  watch = project.new_target(:application, 'TasbihWatch', :watchos, '10.0', nil, :swift)
  watch.product_reference.name = 'TasbihWatch.app'
end
store_ref = add_source(watch_group, watch, 'WatchStore.swift')
add_source(watch_group, watch, 'TasbihWatchApp.swift')
add_source(watch_group, watch, 'ContentView.swift')
assets = ref_for(watch_group, 'Assets.xcassets')
watch.resources_build_phase.add_file_reference(assets, true)
ref_for(watch_group, 'Info.plist')
ref_for(watch_group, 'TasbihWatch.entitlements')
add_frameworks(watch, %w[SwiftUI WatchKit WatchConnectivity WidgetKit])
common_settings(watch, WATCH_ID, 'TasbihWatch/Info.plist', 'TasbihWatch/TasbihWatch.entitlements')
watch.build_configurations.each do |c|
  s = c.build_settings
  s['ASSETCATALOG_COMPILER_APPICON_NAME'] = 'AppIcon'
  s['LD_RUNPATH_SEARCH_PATHS'] = ['$(inherited)', '@executable_path/Frameworks']
  s['ENABLE_PREVIEWS'] = 'NO'
end

# ---- تعقيدة وجه الساعة (WidgetKit)
comp = project.targets.find { |t| t.name == 'TasbihWatchComplication' }
unless comp
  comp = project.new_target(:app_extension, 'TasbihWatchComplication', :watchos, '10.0', nil, :swift)
  comp.product_reference.name = 'TasbihWatchComplication.appex'
end
add_source(comp_group, comp, 'TasbihComplication.swift')
comp.source_build_phase.add_file_reference(store_ref, true)
ref_for(comp_group, 'Info.plist')
ref_for(comp_group, 'TasbihWatchComplication.entitlements')
add_frameworks(comp, %w[SwiftUI WidgetKit])
common_settings(comp, COMPLICATION_ID, 'TasbihWatchComplication/Info.plist',
                'TasbihWatchComplication/TasbihWatchComplication.entitlements')
comp.build_configurations.each do |c|
  c.build_settings['LD_RUNPATH_SEARCH_PATHS'] = ['$(inherited)', '@executable_path/Frameworks', '@executable_path/../../Frameworks']
  c.build_settings['APPLICATION_EXTENSION_API_ONLY'] = 'YES'
end

# التعقيدة داخل تطبيق الساعة
watch.add_dependency(comp) unless watch.dependencies.any? { |d| d.target == comp }
embed_comp = watch.copy_files_build_phases.find { |p| p.name == 'Embed Foundation Extensions' }
unless embed_comp
  embed_comp = watch.new_copy_files_build_phase('Embed Foundation Extensions')
  embed_comp.symbol_dst_subfolder_spec = :plug_ins
end
unless embed_comp.files.any? { |f| f.file_ref == comp.product_reference }
  bf = embed_comp.add_file_reference(comp.product_reference, true)
  bf.settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }
end

# تطبيق الساعة داخل تطبيق الآيفون
app.add_dependency(watch) unless app.dependencies.any? { |d| d.target == watch }
embed_watch = app.copy_files_build_phases.find { |p| p.name == 'Embed Watch Content' }
unless embed_watch
  embed_watch = app.new_copy_files_build_phase('Embed Watch Content')
  embed_watch.dst_subfolder_spec = '16'
  embed_watch.dst_path = '$(CONTENTS_FOLDER_PATH)/Watch'
end
unless embed_watch.files.any? { |f| f.file_ref == watch.product_reference }
  bf = embed_watch.add_file_reference(watch.product_reference, true)
  bf.settings = { 'ATTRIBUTES' => ['RemoveHeadersOnCopy'] }
end

# توقيع Release يدوي (ملفات التعريف ينشئها scripts/ios-signing.py في CI)
{ watch => 'Tasbih AppStore Watch', comp => 'Tasbih AppStore Complication' }.each do |t, profile|
  t.build_configurations.each do |c|
    next unless c.name == 'Release'
    s = c.build_settings
    s['CODE_SIGN_STYLE'] = 'Manual'
    s['CODE_SIGN_IDENTITY'] = 'Apple Distribution'
    s['PROVISIONING_PROFILE_SPECIFIER'] = profile
  end
end

project.save
puts 'OK: watch app + complication added'
