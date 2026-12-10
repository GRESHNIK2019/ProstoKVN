from pathlib import Path
import re

root = Path(__file__).resolve().parent.parent
project = root / 'ProstoKVN'
if 'WindowStyle="None"' in (project / 'MainWindow.xaml').read_text(encoding='utf-8-sig'):
    raise SystemExit('Studio layout is already applied. This migration runs once on the 0.31.1 sources.')

# Preserve existing palette identifiers for the diagnostic and editor views.
for dark in (False, True):
    file = project / 'Themes' / ('PaletteDark.xaml' if dark else 'PaletteLight.xaml')
    text = file.read_text(encoding='utf-8-sig')
    c = dict(
        Canvas='181A20' if dark else 'F5F5F9', Surface='22252D' if dark else 'FFFFFF',
        SurfaceRaised='2B2F39' if dark else 'EDEDF4', Field='20232A' if dark else 'FCFCFE',
        SurfaceHover='2F3340' if dark else 'EFEDF8', TextPrimary='F2F3F7' if dark else '252735',
        TextMuted='ADB3C1' if dark else '626978', AccentSolid='7961D9' if dark else '6750C8',
        AccentText='BAABFF' if dark else '6750C8', AccentSoft='302B46' if dark else 'F0ECFD',
        OnAccent='FFFFFF', Line='343842' if dark else 'DFE0E8',
        BorderStrong='4C5260' if dark else 'C8CAD5', SuccessSoft='203A32' if dark else 'E7F4EE',
        StatusPositive='6ED4B2' if dark else '20745B', WarningSoft='403723' if dark else 'FFF3D9',
        StatusWarning='E9C77D' if dark else '855B10', ErrorText='FFB4AE' if dark else 'B33B43',
        DangerSoft='48272E' if dark else 'FDECEF', DangerInk='FFB4BE' if dark else 'AF2D43',
    )
    def color(m):
        key, old = m.groups()
        if key in c: value = c[key]
        elif key.startswith('ThemeFg'):
            if old in ('ADB8C9','63817B') or key[7:9] in ('47','54','58','5A','60','62','63','64','66','6A','6D'):
                value = c['TextMuted']
            elif key in ('ThemeFgFFFFFF', 'ThemeFgF1FFF6', 'ThemeFgCDE8D9', 'ThemeFgBCE9D6','ThemeFgB7DDD0','ThemeFgB6DDD1'):
                value = 'F2F3F7'
            else: value = c['TextPrimary']
        elif key.startswith('ThemeBg'):
            value = c['SurfaceRaised']
            if key == 'ThemeBgF3F6F2': value = c['Canvas']
            elif key == 'ThemeBgFFFFFF': value = c['Surface']
            elif key == 'ThemeBgF6FAF7': value = c['Field']
            elif key in ('ThemeBg1C615B','ThemeBg276F64','ThemeBg276D65'): value = c['AccentSolid']
            elif key in ('ThemeBg183C42','ThemeBg183F43'): value = '20232D'
            elif key in ('ThemeBgD5EDE1','ThemeBgD6EDE1','ThemeBgE6EFEB','ThemeBgB5EDD1'): value = c['AccentSoft']
        elif key.startswith('ThemeBorder'): value = c['Line']
        elif key.startswith('ThemeStroke'): value = c['TextMuted']
        elif key.startswith('ThemeFill'): value = c['AccentText']
        elif key.startswith('ThemeSelection'): value = c['AccentSoft']
        elif key.startswith('Nav'):
            value = {'NavStrip':c['Canvas'],'NavSurface':'00000000','NavHover':c['SurfaceHover'],
                'NavOutline':'00000000','NavText':c['TextMuted'],'NavSelected':'00000000',
                'NavSelectedText':c['AccentText'],'NavSelectedOutline':'00000000',
                'NavFocus':c['AccentText'],'NavDivider':c['Line']}.get(key,c['Line'])
        elif key.startswith('Rule'):
            value = {'RuleRowHover':c['SurfaceHover'],'RuleSelectedBackground':c['AccentSoft'],
                'RuleSelectedBorder':c['BorderStrong'],'RuleSelectedForeground':c['TextPrimary'],
                'RuleSelectedAccent':c['AccentText']}.get(key,c['Line'])
        else: value = old
        return f'x:Key="{key}" Color="#{value}"'
    text = re.sub(r'x:Key="([^"]+)" Color="#([A-Fa-f0-9]{6,8})"', color, text)
    existing = set(re.findall(r'x:Key="([^"]+)"', text))
    additions = '\n'.join(f' <SolidColorBrush x:Key="{key}" Color="#{value}"/>' for key,value in c.items() if key not in existing)
    file.write_text(text.replace('</ResourceDictionary>', additions+'\n</ResourceDictionary>'), encoding='utf-8')

theme_file = project / 'Themes/StudioTheme.xaml'
t = theme_file.read_text(encoding='utf-8-sig')
def style(name, content):
    global t
    start = t.index(' <Style TargetType="{x:Type '+name+'}">')
    next_style = t.find('\n <Style', start+10)
    if next_style < 0: next_style = t.index('</ResourceDictionary>', start)
    t = t[:start] + content.strip('\n') + '\n' + t[next_style:]

style('TextBox', '''
 <Style TargetType="{x:Type TextBox}">
  <Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/>
  <Setter Property="Background" Value="{DynamicResource Field}"/>
  <Setter Property="BorderBrush" Value="{DynamicResource Line}"/>
  <Setter Property="BorderThickness" Value="1"/><Setter Property="Padding" Value="10,6"/>
  <Setter Property="CaretBrush" Value="{DynamicResource AccentText}"/><Setter Property="FontSize" Value="13"/>
  <Setter Property="SelectionBrush" Value="{DynamicResource ThemeSelectionA2DDC6}"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type TextBox}">
   <Border x:Name="InputFrame" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}"
           BorderThickness="{TemplateBinding BorderThickness}" CornerRadius="7" Padding="{TemplateBinding Padding}">
    <ScrollViewer x:Name="PART_ContentHost"/>
   </Border>
   <ControlTemplate.Triggers>
    <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="InputFrame" Property="BorderBrush" Value="{DynamicResource BorderStrong}"/></Trigger>
    <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="InputFrame" Property="BorderBrush" Value="{DynamicResource AccentText}"/></Trigger>
    <Trigger Property="IsEnabled" Value="False"><Setter TargetName="InputFrame" Property="Opacity" Value="0.45"/></Trigger>
   </ControlTemplate.Triggers>
  </ControlTemplate></Setter.Value></Setter>
 </Style>
''')
style('ComboBox', '''
 <Style TargetType="{x:Type ComboBox}">
  <Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/><Setter Property="Background" Value="{DynamicResource Field}"/>
  <Setter Property="BorderBrush" Value="{DynamicResource Line}"/><Setter Property="BorderThickness" Value="1"/>
  <Setter Property="FontSize" Value="13"/><Setter Property="MaxDropDownHeight" Value="280"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type ComboBox}">
   <Grid>
    <ToggleButton x:Name="DropDownToggle" Focusable="False" ClickMode="Press"
     IsChecked="{Binding IsDropDownOpen,Mode=TwoWay,RelativeSource={RelativeSource TemplatedParent}}">
     <ToggleButton.Template><ControlTemplate TargetType="{x:Type ToggleButton}">
      <Border x:Name="Field" CornerRadius="9"
       Background="{Binding Background,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}"
       BorderBrush="{Binding BorderBrush,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}"
       BorderThickness="{Binding BorderThickness,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}">
       <Grid><Grid.ColumnDefinitions><ColumnDefinition/><ColumnDefinition Width="36"/></Grid.ColumnDefinitions>
        <StackPanel VerticalAlignment="Center" Margin="13,0,0,0">
         <TextBlock x:Name="FieldLabel" Text="{Binding Tag,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}"
          FontSize="11" Foreground="{DynamicResource TextMuted}" Margin="0,0,0,4"/>
         <ContentPresenter IsHitTestVisible="False"
          Content="{Binding SelectionBoxItem,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}"
          ContentTemplate="{Binding SelectionBoxItemTemplate,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}"
          TextElement.Foreground="{DynamicResource TextPrimary}"/>
        </StackPanel>
        <Path Grid.Column="1" Width="9" Height="5" Data="M 1,1 L 5,5 L 9,1" Stroke="{DynamicResource TextMuted}"
         StrokeThickness="1.4" StrokeStartLineCap="Round" StrokeEndLineCap="Round" HorizontalAlignment="Center" VerticalAlignment="Center"/>
       </Grid>
      </Border>
      <ControlTemplate.Triggers>
       <DataTrigger Binding="{Binding Tag,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}" Value="{x:Null}">
        <Setter TargetName="FieldLabel" Property="Visibility" Value="Collapsed"/>
       </DataTrigger>
       <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Field" Property="Background" Value="{DynamicResource SurfaceHover}"/></Trigger>
       <Trigger Property="IsChecked" Value="True"><Setter TargetName="Field" Property="BorderBrush" Value="{DynamicResource AccentText}"/><Setter TargetName="Field" Property="BorderThickness" Value="1"/></Trigger>
       <DataTrigger Binding="{Binding IsKeyboardFocusWithin,RelativeSource={RelativeSource AncestorType={x:Type ComboBox}}}" Value="True">
        <Setter TargetName="Field" Property="BorderBrush" Value="{DynamicResource AccentText}"/><Setter TargetName="Field" Property="BorderThickness" Value="1"/>
       </DataTrigger>
      </ControlTemplate.Triggers>
     </ControlTemplate></ToggleButton.Template>
    </ToggleButton>
    <Popup x:Name="PART_Popup" IsOpen="{TemplateBinding IsDropDownOpen}" Placement="Bottom" PlacementTarget="{Binding ElementName=DropDownToggle}" AllowsTransparency="True" StaysOpen="False">
     <Border MinWidth="{Binding ActualWidth,ElementName=DropDownToggle}" MaxHeight="{TemplateBinding MaxDropDownHeight}"
      Background="{DynamicResource Surface}" BorderBrush="{DynamicResource BorderStrong}" BorderThickness="1" CornerRadius="9" Padding="4" Margin="0,5,0,0">
      <ScrollViewer CanContentScroll="True" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled" Focusable="False">
       <StackPanel IsItemsHost="True" KeyboardNavigation.DirectionalNavigation="Contained"/>
      </ScrollViewer>
     </Border>
    </Popup>
   </Grid>
   <ControlTemplate.Triggers><Trigger Property="IsEnabled" Value="False"><Setter TargetName="DropDownToggle" Property="Opacity" Value="0.4"/></Trigger></ControlTemplate.Triggers>
  </ControlTemplate></Setter.Value></Setter>
 </Style>
''')
style('TabItem', '''
 <Style TargetType="{x:Type TabItem}">
  <Setter Property="Foreground" Value="{DynamicResource TextMuted}"/><Setter Property="FontSize" Value="12"/>
  <Setter Property="FontWeight" Value="Normal"/><Setter Property="Padding" Value="9,11"/>
  <Setter Property="HeaderTemplate"><Setter.Value><DataTemplate><TextBlock Text="{Binding}" Foreground="{Binding Foreground,RelativeSource={RelativeSource AncestorType={x:Type TabItem}}}" FontWeight="SemiBold"/></DataTemplate></Setter.Value></Setter>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type TabItem}">
   <Grid Background="Transparent">
    <Border x:Name="TabSurface" Background="Transparent" CornerRadius="6" Margin="1,4,1,4" Padding="{TemplateBinding Padding}">
     <ContentPresenter ContentSource="Header" HorizontalAlignment="Center" VerticalAlignment="Center"/>
    </Border>
    <Border x:Name="SelectionLine" Height="2" VerticalAlignment="Bottom" Margin="13,0" CornerRadius="1" Background="Transparent"/>
   </Grid>
   <ControlTemplate.Triggers>
    <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="TabSurface" Property="Background" Value="{DynamicResource SurfaceHover}"/></Trigger>
    <Trigger Property="IsSelected" Value="True"><Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/><Setter TargetName="SelectionLine" Property="Background" Value="{DynamicResource AccentText}"/></Trigger>
    <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="TabSurface" Property="Background" Value="{DynamicResource AccentSoft}"/></Trigger>
   </ControlTemplate.Triggers>
  </ControlTemplate></Setter.Value></Setter>
 </Style>
''')
style('CheckBox', '''
 <Style TargetType="{x:Type CheckBox}">
  <Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/><Setter Property="FontSize" Value="13"/>
  <Setter Property="Margin" Value="0,5"/><Setter Property="MinHeight" Value="28"/><Setter Property="Cursor" Value="Hand"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type CheckBox}">
   <Grid Background="Transparent"><Grid.ColumnDefinitions><ColumnDefinition Width="36"/><ColumnDefinition/></Grid.ColumnDefinitions>
    <Border x:Name="SwitchTrack" Width="32" Height="18" CornerRadius="9" Background="{DynamicResource SurfaceRaised}"
     BorderBrush="{DynamicResource BorderStrong}" BorderThickness="1" VerticalAlignment="Center" HorizontalAlignment="Left">
     <Ellipse x:Name="SwitchDot" Width="12" Height="12" Fill="{DynamicResource TextMuted}" HorizontalAlignment="Left" Margin="2,0"/>
    </Border>
    <ContentPresenter Grid.Column="1" ContentSource="Content" Margin="9,0,0,0" VerticalAlignment="Center" RecognizesAccessKey="True" TextElement.Foreground="{TemplateBinding Foreground}"/>
   </Grid>
   <ControlTemplate.Triggers>
    <Trigger Property="IsChecked" Value="True"><Setter TargetName="SwitchTrack" Property="Background" Value="{DynamicResource AccentSolid}"/><Setter TargetName="SwitchTrack" Property="BorderBrush" Value="{DynamicResource AccentSolid}"/><Setter TargetName="SwitchDot" Property="Fill" Value="White"/><Setter TargetName="SwitchDot" Property="HorizontalAlignment" Value="Right"/></Trigger>
    <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="SwitchTrack" Property="BorderBrush" Value="{DynamicResource AccentText}"/></Trigger>
    <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger>
   </ControlTemplate.Triggers>
  </ControlTemplate></Setter.Value></Setter>
 </Style>
''')
t = t.replace('CornerRadius="9" SnapsToDevicePixels="True"', 'CornerRadius="7" SnapsToDevicePixels="True"')
t = t.replace('Property="BorderThickness" Value="2"', 'Property="BorderThickness" Value="1"')
t = t.replace('Value="{DynamicResource ThemeBorderE2AE62}"', 'Value="{DynamicResource AccentText}"')
t = t.replace('Padding="12,5"', 'Padding="12,0"')
t = t.replace('KeyboardNavigation.TabIndex="1"/>', 'KeyboardNavigation.TabIndex="1"/>')
t += ''
extra = '''
 <Style x:Key="GhostButton" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
  <Setter Property="Background" Value="Transparent"/><Setter Property="Foreground" Value="{DynamicResource TextMuted}"/>
  <Setter Property="BorderBrush" Value="Transparent"/><Setter Property="Padding" Value="9,5"/>
  <Style.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter Property="Background" Value="{DynamicResource SurfaceHover}"/><Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/></Trigger></Style.Triggers>
 </Style>
 <Style x:Key="DangerButton" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
  <Setter Property="Background" Value="{DynamicResource DangerSoft}"/><Setter Property="Foreground" Value="{DynamicResource DangerInk}"/><Setter Property="BorderBrush" Value="Transparent"/>
 </Style>
 <Style x:Key="CaptionButton" TargetType="Button" BasedOn="{StaticResource GhostButton}">
  <Setter Property="FontFamily" Value="Segoe MDL2 Assets"/><Setter Property="FontSize" Value="10"/>
  <Setter Property="Width" Value="34"/><Setter Property="Height" Value="28"/><Setter Property="Padding" Value="0"/><Setter Property="Margin" Value="0"/>
 </Style>
 <Style x:Key="PowerButton" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button">
   <Border x:Name="PowerFrame" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="1" CornerRadius="8" Padding="12,0">
    <StackPanel Orientation="Horizontal" HorizontalAlignment="Center" VerticalAlignment="Center">
     <Path Data="M8,1 L8,7 M4.2,3.7 A6,6 0 1 0 11.8,3.7" Width="14" Height="14" Stretch="Uniform" Stroke="{TemplateBinding Foreground}" StrokeThickness="1.6" StrokeStartLineCap="Round" StrokeEndLineCap="Round" Margin="0,0,8,0"/>
     <ContentPresenter VerticalAlignment="Center" TextElement.Foreground="{TemplateBinding Foreground}"/>
    </StackPanel>
   </Border>
   <ControlTemplate.Triggers>
    <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="PowerFrame" Property="Opacity" Value="0.85"/></Trigger>
    <Trigger Property="IsPressed" Value="True"><Setter TargetName="PowerFrame" Property="Opacity" Value="0.65"/></Trigger>
    <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="PowerFrame" Property="BorderBrush" Value="{DynamicResource AccentText}"/></Trigger>
    <Trigger Property="IsEnabled" Value="False"><Setter TargetName="PowerFrame" Property="Opacity" Value="0.45"/></Trigger>
   </ControlTemplate.Triggers>
  </ControlTemplate></Setter.Value></Setter>
 </Style>
 <Style TargetType="ToolTip">
  <Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/><Setter Property="Background" Value="{DynamicResource Surface}"/><Setter Property="FontSize" Value="12"/><Setter Property="MaxWidth" Value="340"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ToolTip"><Border Background="{TemplateBinding Background}" BorderBrush="{DynamicResource BorderStrong}" BorderThickness="1" Padding="12,9" CornerRadius="8"><ContentPresenter TextElement.Foreground="{TemplateBinding Foreground}"/></Border></ControlTemplate></Setter.Value></Setter>
 </Style>
 <Style TargetType="ContextMenu">
  <Setter Property="Background" Value="{DynamicResource Surface}"/><Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ContextMenu"><Border Background="{TemplateBinding Background}" BorderBrush="{DynamicResource BorderStrong}" BorderThickness="1" CornerRadius="8" Padding="4"><StackPanel IsItemsHost="True"/></Border></ControlTemplate></Setter.Value></Setter>
 </Style>
 <Style TargetType="MenuItem">
  <Setter Property="Foreground" Value="{DynamicResource TextPrimary}"/><Setter Property="FontSize" Value="12"/>
  <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="MenuItem"><Border x:Name="MenuSurface" Padding="12,8" CornerRadius="5" Background="Transparent"><ContentPresenter ContentSource="Header" TextElement.Foreground="{TemplateBinding Foreground}"/></Border><ControlTemplate.Triggers><Trigger Property="IsHighlighted" Value="True"><Setter TargetName="MenuSurface" Property="Background" Value="{DynamicResource AccentSoft}"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
 </Style>
'''
t = t.replace('</ResourceDictionary>', extra+'\n</ResourceDictionary>')
theme_file.write_text(t, encoding='utf-8')

window = project / 'MainWindow.xaml'
s = window.read_text(encoding='utf-8-sig')
s = s.replace('xmlns:local="clr-namespace:ProstoKVN"', 'xmlns:local="clr-namespace:ProstoKVN" xmlns:shell="clr-namespace:System.Windows.Shell;assembly=PresentationFramework"')
s = s.replace('FontFamily="Segoe UI Variable" FontSize="13"', 'FontFamily="Segoe UI Variable" FontSize="13" WindowStyle="None" ResizeMode="CanResize"')
s = s.replace('<Window.Resources>', '<shell:WindowChrome.WindowChrome><shell:WindowChrome CaptionHeight="48" ResizeBorderThickness="6" GlassFrameThickness="0" CornerRadius="12" UseAeroCaptionButtons="False"/></shell:WindowChrome.WindowChrome>\n<Window.Resources>', 1)
s = s.replace('FontFamily" Value="Bahnschrift"', 'FontFamily" Value="Segoe UI Variable"')
s = s.replace('Value="14,9"', 'Value="0,10"').replace('Value="1"/>\n  <Setter Property="Padding" Value="0,10"', 'Value="0,0,0,1"/>\n  <Setter Property="Padding" Value="0,10"')
s = s.replace('Property="Background" Value="{DynamicResource ThemeBgFFFFFF}"', 'Property="Background" Value="Transparent"',1)
s = s.replace('CornerRadius="11">', 'CornerRadius="0">',1).replace('CornerRadius="10">','CornerRadius="6">',1)
s = s.replace('TextElement.FontFamily="Bahnschrift"', 'TextElement.FontFamily="Segoe UI Variable"')
s = s.replace('BorderThickness="0,1,0,0" BorderBrush="{TemplateBinding BorderBrush}"\n               Padding="14,12"', 'BorderThickness="0" BorderBrush="{TemplateBinding BorderBrush}"\n               Padding="0,6,0,14"')
s = s.replace('<Grid>\n <Grid.RowDefinitions><RowDefinition Height="50"', '<Border Background="{DynamicResource Canvas}" BorderBrush="{DynamicResource Line}" BorderThickness="1" CornerRadius="12"><Grid>\n <Grid.RowDefinitions><RowDefinition Height="48"',1)
start = s.index(' <Border Background="{DynamicResource ThemeBgFFFFFF}" BorderBrush="{DynamicResource ThemeBorderD6E3DC}" BorderThickness="0,0,0,1">')
end = s.index(' <Grid Grid.Row="1">',start)
s = s[:start] + ''' <Grid Margin="18,0,8,0">
  <Grid.ColumnDefinitions><ColumnDefinition/><ColumnDefinition Width="Auto"/></Grid.ColumnDefinitions>
  <StackPanel Orientation="Horizontal" VerticalAlignment="Center" IsHitTestVisible="False">
   <Grid Width="22" Height="22" Margin="0,0,9,0">
    <Path Data="M3,16 L3,10 A7,7 0 0 1 17,10 L17,16 M7,16 L7,10 A3,3 0 0 1 13,10 L13,16" Stroke="{DynamicResource AccentText}" StrokeThickness="2.2" StrokeStartLineCap="Round" StrokeEndLineCap="Round"/>
    <Ellipse Width="4" Height="4" Fill="{DynamicResource AccentText}" HorizontalAlignment="Center" VerticalAlignment="Bottom"/>
   </Grid>
   <TextBlock Text="ProstoKVN" FontSize="17" FontWeight="SemiBold" VerticalAlignment="Center"/>
   <TextBlock x:Name="VersionText" Text="0.32" FontSize="10" Foreground="{DynamicResource TextMuted}" Margin="9,3,0,0" VerticalAlignment="Center"/>
  </StackPanel>
  <StackPanel Grid.Column="1" Orientation="Horizontal" VerticalAlignment="Center" shell:WindowChrome.IsHitTestVisibleInChrome="True">
   <Button x:Name="ThemeButton" Content="Тёмная" Click="ThemeButton_Click" Style="{StaticResource GhostButton}" FontSize="11" Margin="0,0,9,0" Padding="10,6"/>
   <Border Width="1" Height="14" Background="{DynamicResource Line}" Margin="0,0,7,0"/>
   <Button x:Name="MinimizeWindowButton" Content="&#xE921;" Click="MinimizeWindow_Click" Style="{StaticResource CaptionButton}" ToolTip="Свернуть" AutomationProperties.Name="Свернуть окно"/>
   <Button x:Name="MaximizeWindowButton" Content="&#xE922;" Click="MaximizeWindow_Click" Style="{StaticResource CaptionButton}" ToolTip="Развернуть или восстановить" AutomationProperties.Name="Развернуть или восстановить окно"/>
   <Button x:Name="CloseWindowButton" Content="&#xE8BB;" Click="CloseWindow_Click" Style="{StaticResource CaptionButton}" ToolTip="Закрыть" AutomationProperties.Name="Закрыть приложение"/>
  </StackPanel>
 </Grid>
''' + s[end:]
start = s.index('   <TabItem Header="Подключение">')
end = s.index('   <TabItem Header="Подписки">',start)
s = s[:start] + '''   <TabItem Header="Подключение">
    <Grid x:Name="HomePanel" Margin="20,18,20,16">
     <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition/></Grid.RowDefinitions>
     <Grid Margin="0,0,0,22">
      <Grid.ColumnDefinitions><ColumnDefinition Width="40"/><ColumnDefinition/><ColumnDefinition Width="Auto"/></Grid.ColumnDefinitions>
      <Border x:Name="ConnectionStateBadge" Width="32" Height="32" CornerRadius="10" Background="{DynamicResource SurfaceRaised}" VerticalAlignment="Center">
       <TextBlock x:Name="ConnectionIcon" Text="&#xE7E8;" FontFamily="Segoe MDL2 Assets" FontSize="15" Foreground="{DynamicResource TextMuted}" HorizontalAlignment="Center" VerticalAlignment="Center"/>
      </Border>
      <StackPanel Grid.Column="1" Margin="8,0,12,0" VerticalAlignment="Center">
       <TextBlock x:Name="ConnectionTitle" Text="VPN выключен" FontSize="22" FontWeight="SemiBold" ToolTip="{Binding Text,RelativeSource={RelativeSource Self}}"/>
       <TextBlock x:Name="ConnectionHint" Text="Выберите сервер и подключитесь." FontSize="12" Foreground="{DynamicResource TextMuted}" Margin="0,4,0,0" ToolTip="{Binding Text,RelativeSource={RelativeSource Self}}"/>
      </StackPanel>
      <Button x:Name="ConnectButton" Grid.Column="2" Style="{StaticResource PowerButton}" Content="Подключиться" Click="Connect_Click" Width="156" Height="40" FontSize="12" Margin="0" VerticalAlignment="Center"/>
      <Button x:Name="DisconnectButton" Grid.Column="2" Style="{StaticResource TertiaryButton}" Content="Отменить" Click="Disconnect_Click" Visibility="Collapsed" Width="156" Height="40" FontSize="12" Margin="0" VerticalAlignment="Center"/>
     </Grid>
     <Border Grid.Row="1" Background="{DynamicResource Surface}" BorderBrush="{DynamicResource Line}" BorderThickness="1" CornerRadius="12">
      <Grid><Grid.RowDefinitions><RowDefinition Height="64"/><RowDefinition Height="1"/><RowDefinition Height="50"/></Grid.RowDefinitions>
       <ComboBox x:Name="ServerBox" Tag="Сервер подключения" Background="Transparent" BorderThickness="0" Margin="1" FontSize="14"
        SelectionChanged="ServerBox_SelectionChanged" AutomationProperties.Name="Сервер VPN">
        <ComboBox.ToolTip><StackPanel><TextBlock Text="{Binding SelectedItem,ElementName=ServerBox}" TextWrapping="Wrap" MaxWidth="310"/><TextBlock Text="{Binding Text,ElementName=ServerHint}" FontSize="11" Foreground="{DynamicResource TextMuted}" TextWrapping="Wrap" MaxWidth="310" Margin="0,5,0,0"/></StackPanel></ComboBox.ToolTip>
       </ComboBox>
       <Border Grid.Row="1" Height="1" Background="{DynamicResource Line}" Margin="14,0"/>
       <Grid Grid.Row="2"><Grid.ColumnDefinitions><ColumnDefinition/><ColumnDefinition Width="285"/></Grid.ColumnDefinitions>
        <TextBlock Text="Режим подключения" FontSize="12" Foreground="{DynamicResource TextMuted}" Margin="14,0,0,0" VerticalAlignment="Center"/>
        <ComboBox x:Name="ModeBox" Grid.Column="1" Height="38" Margin="0,0,7,0" Background="Transparent" BorderThickness="0" FontSize="13"
         SelectionChanged="ModeBox_SelectionChanged" AutomationProperties.Name="Режим VPN" ToolTip="{Binding Text,ElementName=ModeDescription}">
         <ComboBoxItem Tag="smart" Content="Умный режим"/><ComboBoxItem Tag="vpn" Content="Весь интернет через VPN"/><ComboBoxItem Tag="direct" Content="Без VPN"/>
        </ComboBox>
       </Grid>
      </Grid>
     </Border>
     <TextBlock x:Name="ServerHint" Visibility="Collapsed"/><TextBlock x:Name="ModeDescription" Visibility="Collapsed"/>
     <DockPanel Grid.Row="2" Margin="0,12,0,0">
      <Button x:Name="CoverageSettingsButton" Content="Изменить" Click="SettingsLink_Click" DockPanel.Dock="Right" Style="{StaticResource GhostButton}" FontSize="12" Margin="0" Padding="9,5"/>
      <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
       <TextBlock Text="&#xE7F4;" FontFamily="Segoe MDL2 Assets" FontSize="12" Foreground="{DynamicResource TextMuted}" VerticalAlignment="Center" Margin="2,0,8,0"/>
       <TextBlock x:Name="CoverageHint" Text="Браузер и системный прокси" FontSize="12" Foreground="{DynamicResource TextMuted}" VerticalAlignment="Center"/>
      </StackPanel>
     </DockPanel>
     <Border x:Name="PendingSettingsBanner" Grid.Row="3" Visibility="Collapsed" Background="{DynamicResource AccentSoft}" CornerRadius="8" Padding="10,7" Margin="0,12,0,0">
      <DockPanel><Button DockPanel.Dock="Right" Content="Применить" Click="ApplyConnectionSettings_Click" Margin="10,0,0,0" Padding="10,5" FontSize="12"/>
       <TextBlock Text="Настройки изменены" VerticalAlignment="Center" FontSize="12" ToolTip="Переподключитесь, чтобы применить настройки."/></DockPanel>
     </Border>
    </Grid>
   </TabItem>
''' + s[end:]
s = s.replace('</Grid>\n</Window>', '</Grid></Border>\n</Window>')
s = s.replace('Margin="22,2,0,14"', 'Margin="45,0,0,14"').replace('Margin="22,2,0,8"', 'Margin="45,0,0,8"')
s = s.replace('x:Name="RemoveSubscriptionButton" Content="Удалить выбранную"','x:Name="RemoveSubscriptionButton" Content="Удалить выбранную"')
# Destructive actions get the same restrained warning treatment.
for name in ('RemoveSubscriptionButton','RemoveRuleButton'):
    s = re.sub(r'(<Button x:Name="'+name+r'".*?Style=")\{StaticResource TertiaryButton\}', r'\1{StaticResource DangerButton}', s, flags=re.S)
window.write_text(s,encoding='utf-8')

onboard = project / 'OnboardingView.xaml'
s = onboard.read_text(encoding='utf-8-sig').replace('FontFamily="Bahnschrift"','FontFamily="Segoe UI Variable"')
s = s.replace('Text="Добавьте подписку"','Text="Начнём с вашей подписки"')
onboard.write_text(s,encoding='utf-8')
