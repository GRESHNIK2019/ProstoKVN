from pathlib import Path
import re
import xml.etree.ElementTree as ET

root=Path(r"D:\VEGACRMP_DEV\tools\vega_vpn_client")
xaml_path=root/"ProstoKVN"/"MainWindow.xaml"
src=xaml_path.read_text(encoding="utf-8-sig")
assert "<TabItem Header=\"Маршруты\">" in src and "<TabItem Header=\"Настройки\">" in src
assert "<TabItem Header=\"Журнал\">" in src
assert 'x:Key="CompactSectionStyle"' not in src

styles = """ <Style x:Key="CompactSectionStyle" TargetType="{x:Type Expander}">
  <Setter Property="Foreground" Value="{DynamicResource ThemeFg173B3E}"/>
  <Setter Property="Background" Value="{DynamicResource ThemeBgFFFFFF}"/>
  <Setter Property="BorderBrush" Value="{DynamicResource ThemeBorderD5E3DD}"/>
  <Setter Property="BorderThickness" Value="1"/>
  <Setter Property="Padding" Value="14,9"/>
  <Setter Property="Margin" Value="0,0,0,10"/>
  <Setter Property="Template">
   <Setter.Value>
    <ControlTemplate TargetType="{x:Type Expander}">
     <Border x:Name="SectionFrame" Background="{TemplateBinding Background}"
             BorderBrush="{TemplateBinding BorderBrush}"
             BorderThickness="{TemplateBinding BorderThickness}" CornerRadius="11">
      <DockPanel LastChildFill="True">
       <ToggleButton x:Name="SectionToggle" DockPanel.Dock="Top"
                     IsChecked="{Binding IsExpanded, RelativeSource={RelativeSource TemplatedParent}, Mode=TwoWay}"
                     Content="{TemplateBinding Header}" Padding="{TemplateBinding Padding}"
                     Background="Transparent" Foreground="{TemplateBinding Foreground}"
                     BorderThickness="0" Cursor="Hand">
        <ToggleButton.Template>
         <ControlTemplate TargetType="{x:Type ToggleButton}">
          <Border x:Name="HeaderSurface" Padding="{TemplateBinding Padding}"
                  Background="Transparent" CornerRadius="10">
           <Grid>
            <Grid.ColumnDefinitions>
             <ColumnDefinition Width="*"/>
             <ColumnDefinition Width="20"/>
            </Grid.ColumnDefinitions>
            <ContentPresenter Grid.Column="0" Content="{TemplateBinding Content}"
                              VerticalAlignment="Center" HorizontalAlignment="Stretch"
                              TextElement.Foreground="{TemplateBinding Foreground}"
                              TextElement.FontFamily="Bahnschrift"
                              TextElement.FontSize="14" TextElement.FontWeight="SemiBold"/>
            <Path Grid.Column="1" Width="13" Height="9"
                  Data="M 1,1 L 6.5,7 L 12,1" StrokeThickness="2"
                  Stroke="{DynamicResource ThemeFg608079}"
                  StrokeStartLineCap="Round" StrokeEndLineCap="Round"
                  RenderTransformOrigin="0.5,0.5" HorizontalAlignment="Right"
                  VerticalAlignment="Center">
             <Path.RenderTransform><RotateTransform x:Name="ChevronRotate" Angle="0"/></Path.RenderTransform>
            </Path>
           </Grid>
          </Border>
          <ControlTemplate.Triggers>
           <Trigger Property="IsChecked" Value="True">
            <Setter TargetName="ChevronRotate" Property="Angle" Value="180"/>
            <Setter TargetName="HeaderSurface" Property="Background" Value="{DynamicResource ThemeBgEFF5F1}"/>
           </Trigger>
           <Trigger Property="IsMouseOver" Value="True">
            <Setter TargetName="HeaderSurface" Property="Background" Value="{DynamicResource ThemeBgEAF3ED}"/>
           </Trigger>
           <Trigger Property="IsKeyboardFocused" Value="True">
            <Setter TargetName="HeaderSurface" Property="Background" Value="{DynamicResource ThemeBgEAF3ED}"/>
           </Trigger>
          </ControlTemplate.Triggers>
         </ControlTemplate>
        </ToggleButton.Template>
       </ToggleButton>
       <Border x:Name="AccordionContent" Visibility="Collapsed"
               BorderThickness="0,1,0,0" BorderBrush="{TemplateBinding BorderBrush}"
               Padding="14,12">
        <ContentPresenter ContentSource="Content" HorizontalAlignment="Stretch"
                          VerticalAlignment="Stretch"/>
       </Border>
      </DockPanel>
     </Border>
     <ControlTemplate.Triggers>
      <Trigger Property="IsExpanded" Value="True">
       <Setter TargetName="AccordionContent" Property="Visibility" Value="Visible"/>
      </Trigger>
     </ControlTemplate.Triggers>
    </ControlTemplate>
   </Setter.Value>
  </Setter>
 </Style>
 <Style x:Key="CompactRuleGroupStyle" TargetType="{x:Type Expander}"
        BasedOn="{StaticResource CompactSectionStyle}">
  <Setter Property="Padding" Value="10,5"/>
  <Setter Property="Margin" Value="0,0,0,4"/>
  <Setter Property="Background" Value="{DynamicResource ThemeBgEFF5F1}"/>
  <Setter Property="BorderBrush" Value="{DynamicResource ThemeBorderC9DBD4}"/>
 </Style>
"""
anchor='  <ResourceDictionary.MergedDictionaries><ResourceDictionary Source="Themes/PaletteLight.xaml"/><ResourceDictionary Source="Themes/StudioTheme.xaml"/></ResourceDictionary.MergedDictionaries>'
assert src.count(anchor)==1
src=src.replace(anchor,anchor+"\n"+styles,1)

def replace_tab(text,title,body):
    pattern=r'(<TabItem Header="'+re.escape(title)+r'">)(.*?)(</TabItem>)'
    m=re.search(pattern,text,re.S)
    assert m, "Missing tab "+title
    return text[:m.start()]+m.group(1)+"\n"+body+"\n"+m.group(3)+text[m.end():]

# Keep the existing route inputs, controls and callbacks. Only replace their
# surrounding sections and the nested service group's collapsed headers.
pat=r'(<TabItem Header="Маршруты">)(.*?)(</TabItem>)'
m=re.search(pat,src,re.S);assert m
routes=m.group(2)
for label,name,expanded in [
    ("Добавить исключение","AddRuleSection","False"),
    ("Правила, сгруппированные по сервисам","RuleGroupsSection","True"),
    ("Диагностика домена","ProbeSection","False"),
]:
    original=f'<GroupBox Header="{label}">'
    replacement=f'<Expander x:Name="{name}" Style="{{StaticResource CompactSectionStyle}}" IsExpanded="{expanded}" Header="{label}">'
    assert routes.count(original)==1,original
    routes=routes.replace(original,replacement)
assert routes.count("</GroupBox>")==3
routes=routes.replace("</GroupBox>","</Expander>")
group_pattern=r'<Expander IsExpanded="False" Loaded="ServiceGroup_Loaded" Expanded="ServiceGroup_Expanded" Collapsed="ServiceGroup_Collapsed" Margin="0,0,0,5" BorderThickness="1"\s*Background="\{DynamicResource ThemeBgEFF5F1\}" BorderBrush="\{DynamicResource ThemeBorderC9DBD4\}"\s*Foreground="\{DynamicResource ThemeFg1A3E42\}">'
new_group='<Expander IsExpanded="False" Loaded="ServiceGroup_Loaded" Expanded="ServiceGroup_Expanded" Collapsed="ServiceGroup_Collapsed" Style="{StaticResource CompactRuleGroupStyle}">'
routes,count=re.subn(group_pattern,new_group,routes)
assert count==1,count
routes=routes.replace('Text="{Binding Name}" FontWeight="SemiBold" FontSize="13"','Text="{Binding Name}" FontWeight="SemiBold" FontSize="12.5" TextTrimming="CharacterEllipsis" ToolTip="{Binding Name}"')
src=src[:m.start()]+m.group(1)+routes+m.group(3)+src[m.end():]

settings=""" <ScrollViewer x:Name="SettingsPageScroll" VerticalScrollBarVisibility="Auto"
               HorizontalScrollBarVisibility="Disabled" PanningMode="VerticalOnly"
               Margin="22,15,22,15">
  <StackPanel Margin="2">
   <TextBlock Text="Настройки" FontFamily="Bahnschrift" FontSize="24"
              FontWeight="SemiBold" Margin="0,0,0,3"/>
   <TextBlock Text="Открой нужный раздел — остальные не занимают место."
              FontSize="12" Foreground="{DynamicResource ThemeFg66817C}"
              Margin="0,0,0,14" TextWrapping="Wrap"/>
   <Expander x:Name="SubscriptionSection" Style="{StaticResource CompactSectionStyle}" IsExpanded="False">
    <Expander.Header>
     <DockPanel LastChildFill="True">
      <TextBlock x:Name="ImportSummary" DockPanel.Dock="Right" Text="Нет серверов"
                 Foreground="{DynamicResource ThemeFg608079}" FontSize="11"
                 Margin="10,0,9,0" VerticalAlignment="Center" MaxWidth="170"
                 TextTrimming="CharacterEllipsis"/>
      <TextBlock Text="Подписка 3x-ui" FontWeight="SemiBold" FontSize="14"
                 Foreground="{DynamicResource ThemeFg173B3E}" VerticalAlignment="Center"/>
     </DockPanel>
    </Expander.Header>
    <StackPanel>
     <TextBlock Text="Ссылка сохраняется зашифрованной в профиле Windows."
                Foreground="{DynamicResource ThemeFg66817C}" FontSize="12"
                Margin="0,0,0,9" TextWrapping="Wrap"/>
     <TextBox x:Name="SubscriptionBox" Height="37"
              ToolTip="Ссылка на подписку 3x-ui"/>
     <Button x:Name="ImportButton" Content="Импортировать подписку"
             Click="Import_Click" HorizontalAlignment="Left" Margin="0,10,0,0"/>
    </StackPanel>
   </Expander>
   <Expander x:Name="RoutingSection" Header="Режим и маршрутизация"
             Style="{StaticResource CompactSectionStyle}" IsExpanded="True">
    <StackPanel>
     <TextBlock Text="Режим подключения" FontSize="12"
                Foreground="{DynamicResource ThemeFg5A7976}" Margin="0,0,0,5"/>
     <ComboBox x:Name="ModeBox" Height="39" SelectionChanged="ModeBox_SelectionChanged">
      <ComboBoxItem Tag="smart" Content="Умный — VPN только при необходимости"/>
      <ComboBoxItem Tag="vpn" Content="Весь интернет через VPN"/>
      <ComboBoxItem Tag="direct" Content="Весь интернет напрямую"/>
     </ComboBox>
     <CheckBox x:Name="AutoLearnBox" Content="Автоматически проверять доступность сайтов"
               IsChecked="True" Click="SettingsChanged_Click" Margin="0,13,0,2"/>
     <CheckBox x:Name="TunBox" Content="Использовать TUN для всех приложений"
               Click="SettingsChanged_Click" Margin="0,6,0,0"/>
     <TextBlock Text="TUN требует прав администратора. Настройки режима и TUN применяются после переподключения."
                TextWrapping="Wrap" FontSize="11.5"
                Foreground="{DynamicResource ThemeFg66817C}" Margin="0,9,0,0"/>
    </StackPanel>
   </Expander>
   <Expander x:Name="UpdateSection" Style="{StaticResource CompactSectionStyle}"
             IsExpanded="False">
    <Expander.Header>
     <DockPanel LastChildFill="True">
      <TextBlock x:Name="UpdateStatusText" DockPanel.Dock="Right" Text="Не проверено"
                 Foreground="{DynamicResource ThemeFg608079}" FontSize="11"
                 Margin="12,0,10,0" MaxWidth="240" TextTrimming="CharacterEllipsis"
                 VerticalAlignment="Center"/>
      <TextBlock Text="Обновления" FontWeight="SemiBold" FontSize="14"
                 Foreground="{DynamicResource ThemeFg173B3E}" VerticalAlignment="Center"/>
     </DockPanel>
    </Expander.Header>
    <StackPanel>
     <TextBlock Text="Проверка официальных стабильных релизов GitHub. Установка выполняется только после подтверждения."
                Foreground="{DynamicResource ThemeFg66817C}" FontSize="12"
                TextWrapping="Wrap" Margin="0,0,0,10"/>
     <Button x:Name="CheckUpdateButton" Content="Проверить обновления"
             Click="CheckUpdate_Click" HorizontalAlignment="Left"/>
    </StackPanel>
   </Expander>
  </StackPanel>
 </ScrollViewer>"""
src=replace_tab(src,"Настройки",settings)
journal=""" <Grid Margin="22,15,22,15">
  <Grid.RowDefinitions>
   <RowDefinition Height="Auto"/>
   <RowDefinition Height="*"/>
   <RowDefinition Height="Auto"/>
  </Grid.RowDefinitions>
  <StackPanel Margin="0,0,0,10">
   <TextBlock Text="Журнал событий" FontFamily="Bahnschrift"
              FontSize="23" FontWeight="SemiBold"/>
   <TextBlock Text="Подключение, маршрутизация и диагностика в реальном времени."
              Foreground="{DynamicResource ThemeFg62817B}" FontSize="12"
              Margin="0,4,0,0" TextWrapping="Wrap"/>
  </StackPanel>
  <Expander x:Name="LogSection" Grid.Row="1" Header="События подключения"
            Style="{StaticResource CompactSectionStyle}" IsExpanded="True"
            Margin="0,0,0,8">
   <Border Background="{DynamicResource ThemeBg183C42}" CornerRadius="8" Padding="9">
    <TextBox x:Name="LogBox" IsReadOnly="True" TextWrapping="NoWrap"
             BorderThickness="0" Background="Transparent"
             Foreground="{DynamicResource ThemeFgCDE8D9}"
             VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Auto"
             FontFamily="Consolas" FontSize="11.5" Padding="3"/>
   </Border>
  </Expander>
  <Expander x:Name="LogHelpSection" Grid.Row="2" Header="Как читать журнал"
            Style="{StaticResource CompactSectionStyle}" IsExpanded="False" Margin="0">
   <TextBlock Text="Здесь отображаются технические события VPN, ошибки маршрутов и подключения. Длинные строки можно прокручивать по горизонтали."
              Foreground="{DynamicResource ThemeFg66817C}" FontSize="12"
              TextWrapping="Wrap"/>
  </Expander>
 </Grid>"""
src=replace_tab(src,"Журнал",journal)
# Validate XAML as XML before saving. ElementTree parses custom WPF tags.
ET.fromstring(src)
assert all(src.count('x:Name="'+id+'"')==1 for id in [
    "RulesList","SubscriptionBox","ImportSummary","ModeBox","CheckUpdateButton",
    "UpdateStatusText","LogBox","SubscriptionSection","RoutingSection","UpdateSection",
    "AddRuleSection","RuleGroupsSection","ProbeSection","LogSection","LogHelpSection"])
xaml_path.write_text(src,encoding="utf-8-sig",newline="\r\n")
print("ACCORDION_STYLE_APPLIED",True)
print("COLLAPSIBLE_SECTIONS",8)
print("XAML_LINES",len(src.splitlines()))
